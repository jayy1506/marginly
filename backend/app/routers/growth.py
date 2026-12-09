import csv
import hashlib
import io

from fastapi import APIRouter, Depends, HTTPException, Query, Request as FastAPIRequest, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db, require_admin
from app.core.limiter import limiter
from app.core.sanitizer import sanitize_csv_cell, sanitize_text
from app.models.audit import AuditLog
from app.models.commercial import AnalyticsEvent
from app.models.growth import (
    InstitutionalEnquiry,
    Lead,
    OnboardingDraft,
    ReferralReward,
    ResourceArticle,
)
from app.models.payment import Payment, PaymentStatus
from app.models.request import Request, RequestStatus
from app.models.user import User
from app.routers.commercial import _get_pricing_config

router = APIRouter(tags=["growth"])

LEAD_STAGES = {
    "new_enquiry",
    "contacted",
    "interested",
    "quotation_sent",
    "awaiting_response",
    "converted",
    "lost",
    "follow_up_required",
}

_SEED_RESOURCES = [
    {
        "slug": "ieee-vs-apa-citation-guide",
        "title": "IEEE vs APA Citation & Reference Formatting Guide",
        "category": "citation-styles",
        "tags": "ieee,apa,citations,references",
        "summary": "A concise factual comparison of numbered IEEE citations and author-year APA 7th edition formatting.",
        "content_md": "IEEE uses bracketed sequential numbers [1] matched to a numbered bibliography, whereas APA 7th uses author-year in-text citations (Smith, 2024) ordered alphabetically.",
        "seo_title": "IEEE vs APA Citation Formatting Guide | Marginly",
        "seo_description": "Learn key differences between IEEE and APA 7th edition academic citation styles.",
        "featured": True,
    },
    {
        "slug": "imrad-manuscript-structure-checklist",
        "title": "IMRaD Manuscript Preparation Checklist",
        "category": "manuscript-preparation",
        "tags": "imrad,structure,journal",
        "summary": "Essential pre-submission checks for Introduction, Methods, Results, and Discussion sections.",
        "content_md": "Ensure your abstract covers objective, methods, results, and conclusion within 150-250 words, figures are >=300 DPI, and all in-text citations match your reference list.",
        "seo_title": "IMRaD Manuscript Preparation Checklist | Marginly",
        "seo_description": "Step-by-step academic manuscript structure and pre-submission checklist.",
        "featured": True,
    },
]


def _ensure_seed_resources(db: Session) -> None:
    if db.query(ResourceArticle).count() == 0:
        for item in _SEED_RESOURCES:
            db.add(ResourceArticle(**item, published=True))
        db.commit()


# ─── Schemas ──────────────────────────────────────────────────────────────────

class LeadCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    manuscript_type: str | None = Field(None, max_length=40)
    service_interest: str | None = Field(None, max_length=64)
    utm_source: str | None = Field(None, max_length=64)
    utm_medium: str | None = Field(None, max_length=64)
    utm_campaign: str | None = Field(None, max_length=64)
    consent: bool = False
    notes: str | None = Field(None, max_length=2000)


class LeadUpdate(BaseModel):
    stage: str | None = None
    notes: str | None = Field(None, max_length=2000)
    tags: str | None = Field(None, max_length=255)
    follow_up_date: str | None = Field(None, max_length=20)


class OnboardingInput(BaseModel):
    session_id: str = Field(..., min_length=4, max_length=64)
    manuscript_type: str = Field(..., max_length=40)
    service_needed: str | None = Field(None, max_length=64)
    target_journal: str | None = Field(None, max_length=200)
    word_count: int | None = Field(None, gt=0, le=500000)
    deadline: str | None = Field(None, max_length=32)
    formatting_required: bool = False
    statistical_review_required: bool = False


class ResourceCreate(BaseModel):
    slug: str = Field(..., min_length=3, max_length=120)
    title: str = Field(..., min_length=5, max_length=220)
    category: str = Field(..., min_length=2, max_length=64)
    tags: str | None = Field(None, max_length=255)
    summary: str = Field(..., min_length=10, max_length=1000)
    content_md: str = Field(..., min_length=20, max_length=50000)
    seo_title: str | None = Field(None, max_length=200)
    seo_description: str | None = Field(None, max_length=300)
    published: bool = True
    featured: bool = False


class InstitutionalCreate(BaseModel):
    institution_name: str = Field(..., min_length=2, max_length=200)
    department: str = Field(..., min_length=2, max_length=150)
    contact_name: str = Field(..., min_length=2, max_length=120)
    contact_email: EmailStr
    estimated_volume: int = Field(..., ge=1, le=10000)
    requested_services: str = Field(..., min_length=2, max_length=255)
    notes: str | None = Field(None, max_length=2000)


class InstitutionalUpdate(BaseModel):
    status: str = Field(..., pattern="^(new|reviewed|quoted|approved|declined)$")
    quoted_amount: int | None = Field(None, gt=0)


class ReferralClaimInput(BaseModel):
    referral_code: str = Field(..., min_length=4, max_length=32)
    request_id: int


# ─── Module 1 & 3: Leads & CRM ────────────────────────────────────────────────

def _recommend_service(manuscript_type: str | None, formatting_required: bool, statistical_required: bool, cfg: dict) -> dict:
    mt = (manuscript_type or "").lower()
    if "thesis" in mt or "dissertation" in mt:
        return {"service": "thesis", "label": "Thesis & Dissertation Support", "price_inr": None, "pricing_note": "Custom quote after editorial review"}
    if "project" in mt:
        return {"service": "project", "label": "Research Project & Technical Report", "price_inr": None, "pricing_note": "Custom quote after editorial review"}
    if "journal" in mt or formatting_required or statistical_required:
        return {"service": "journal_paper", "label": "Journal Paper Formatting & Review", "price_inr": cfg["journal_price"], "pricing_note": "Fixed 3-day turnaround"}
    return {"service": "article", "label": "Research Article Editing", "price_inr": cfg["article_price"], "pricing_note": "Fixed 1-day turnaround"}


@router.post("/growth/leads", status_code=status.HTTP_201_CREATED)
@limiter.limit("20/minute")
def capture_lead(request: FastAPIRequest, payload: LeadCreate, db: Session = Depends(get_db)):
    cfg = _get_pricing_config(db)
    rec = _recommend_service(payload.manuscript_type, False, False, cfg)
    lead = Lead(
        name=sanitize_text(payload.name) or payload.name,
        email=payload.email.lower().strip(),
        manuscript_type=sanitize_text(payload.manuscript_type),
        service_interest=sanitize_text(payload.service_interest) or rec["service"],
        stage="new_enquiry",
        utm_source=sanitize_text(payload.utm_source),
        utm_medium=sanitize_text(payload.utm_medium),
        utm_campaign=sanitize_text(payload.utm_campaign),
        consent=payload.consent,
        notes=sanitize_text(payload.notes),
    )
    db.add(lead)
    db.add(AnalyticsEvent(event_name="lead_captured", service_type=lead.service_interest, source=lead.utm_source))
    db.commit()
    db.refresh(lead)
    return {"id": lead.id, "stage": lead.stage, "recommended_service": rec}


@router.get("/admin/leads")
def list_leads(stage: str | None = Query(None), db: Session = Depends(get_db), admin_user: User = Depends(require_admin)):
    q = db.query(Lead)
    if stage:
        q = q.filter(Lead.stage == stage)
    return q.order_by(Lead.created_at.desc()).limit(200).all()


@router.put("/admin/leads/{lead_id}")
def update_lead(lead_id: int, payload: LeadUpdate, db: Session = Depends(get_db), admin_user: User = Depends(require_admin)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    if payload.stage:
        if payload.stage not in LEAD_STAGES:
            raise HTTPException(status_code=400, detail="Invalid CRM lead stage.")
        lead.stage = payload.stage
    if payload.notes is not None:
        lead.notes = sanitize_text(payload.notes)
    if payload.tags is not None:
        lead.tags = sanitize_text(payload.tags)
    if payload.follow_up_date is not None:
        lead.follow_up_date = sanitize_text(payload.follow_up_date)
    db.add(AuditLog(admin_email=admin_user.email, action="CRM_UPDATE_LEAD", details=f"Lead #{lead.id} stage={lead.stage}"))
    db.commit()
    db.refresh(lead)
    return lead


@router.get("/admin/leads/export.csv")
def export_leads_csv(db: Session = Depends(get_db), admin_user: User = Depends(require_admin)):
    leads = db.query(Lead).order_by(Lead.created_at.desc()).all()
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["ID", "Name", "Email", "Stage", "ServiceInterest", "UTMSource", "Consent", "CreatedAt"])
    for ld in leads:
        w.writerow([
            ld.id,
            sanitize_csv_cell(ld.name),
            sanitize_csv_cell(ld.email),
            sanitize_csv_cell(ld.stage),
            sanitize_csv_cell(ld.service_interest or ""),
            sanitize_csv_cell(ld.utm_source or ""),
            ld.consent,
            ld.created_at.isoformat(),
        ])
    buf.seek(0)
    return StreamingResponse(io.BytesIO(buf.getvalue().encode("utf-8")), media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="marginly_leads.csv"'})


# ─── Module 4: Smart Onboarding ───────────────────────────────────────────────

@router.post("/growth/onboarding/save")
def save_onboarding_draft(payload: OnboardingInput, db: Session = Depends(get_db)):
    cfg = _get_pricing_config(db)
    rec = _recommend_service(payload.manuscript_type, payload.formatting_required, payload.statistical_review_required, cfg)
    draft = db.query(OnboardingDraft).filter(OnboardingDraft.session_id == payload.session_id).first()
    if not draft:
        draft = OnboardingDraft(session_id=payload.session_id)
        db.add(draft)
    draft.manuscript_type = sanitize_text(payload.manuscript_type)
    draft.service_needed = sanitize_text(payload.service_needed)
    draft.target_journal = sanitize_text(payload.target_journal)
    draft.word_count = payload.word_count
    draft.deadline = sanitize_text(payload.deadline)
    draft.formatting_required = payload.formatting_required
    draft.statistical_review_required = payload.statistical_review_required
    draft.recommended_service = rec["service"]
    db.commit()
    db.refresh(draft)
    return {"session_id": draft.session_id, "recommended_service": rec}


@router.get("/growth/onboarding/{session_id}")
def get_onboarding_draft(session_id: str, db: Session = Depends(get_db)):
    draft = db.query(OnboardingDraft).filter(OnboardingDraft.session_id == session_id).first()
    if not draft:
        raise HTTPException(status_code=404, detail="Onboarding draft not found")
    cfg = _get_pricing_config(db)
    rec = _recommend_service(draft.manuscript_type, draft.formatting_required, draft.statistical_review_required, cfg)
    return {"draft": draft, "recommended_service": rec}


# ─── Module 6: Resource Center (CMS) ──────────────────────────────────────────

@router.get("/resources")
def list_resources(category: str | None = Query(None), search: str | None = Query(None), db: Session = Depends(get_db)):
    _ensure_seed_resources(db)
    q = db.query(ResourceArticle).filter(ResourceArticle.published.is_(True))
    if category:
        q = q.filter(ResourceArticle.category == category)
    if search:
        s = f"%{search.strip()}%"
        q = q.filter(ResourceArticle.title.ilike(s) | ResourceArticle.summary.ilike(s))
    return q.order_by(ResourceArticle.featured.desc(), ResourceArticle.published_at.desc()).all()


@router.get("/resources/{slug}")
def get_resource(slug: str, db: Session = Depends(get_db)):
    _ensure_seed_resources(db)
    art = db.query(ResourceArticle).filter(ResourceArticle.slug == slug, ResourceArticle.published.is_(True)).first()
    if not art:
        raise HTTPException(status_code=404, detail="Resource not found")
    return art


@router.post("/admin/resources", status_code=status.HTTP_201_CREATED)
def create_resource(payload: ResourceCreate, db: Session = Depends(get_db), admin_user: User = Depends(require_admin)):
    if db.query(ResourceArticle).filter(ResourceArticle.slug == payload.slug).first():
        raise HTTPException(status_code=409, detail="Slug already exists")
    art = ResourceArticle(
        slug=sanitize_text(payload.slug) or payload.slug,
        title=sanitize_text(payload.title) or payload.title,
        category=sanitize_text(payload.category) or payload.category,
        tags=sanitize_text(payload.tags),
        summary=sanitize_text(payload.summary) or payload.summary,
        content_md=payload.content_md,
        seo_title=sanitize_text(payload.seo_title),
        seo_description=sanitize_text(payload.seo_description),
        published=payload.published,
        featured=payload.featured,
    )
    db.add(art)
    db.commit()
    db.refresh(art)
    return art


# ─── Module 7: Referral Rewards & Fraud Prevention ────────────────────────────

@router.post("/referrals/claim", status_code=status.HTTP_201_CREATED)
def claim_referral_reward(payload: ReferralClaimInput, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    code_clean = payload.referral_code.strip().upper()
    referrer = db.query(User).filter(User.referral_code == code_clean).first()
    if not referrer:
        raise HTTPException(status_code=404, detail="Invalid referral code.")
    if referrer.id == current_user.id or referrer.email == current_user.email:
        raise HTTPException(status_code=400, detail="Self-referrals are not permitted.")

    req = db.query(Request).filter(Request.id == payload.request_id, Request.user_id == current_user.id).first()
    if not req or not req.payment or req.payment.status != PaymentStatus.VERIFIED:
        raise HTTPException(status_code=400, detail="Referral rewards require a verified paid order.")

    if db.query(ReferralReward).filter((ReferralReward.referred_user_id == current_user.id) | (ReferralReward.request_id == req.id)).first():
        raise HTTPException(status_code=409, detail="Referral reward already claimed for this user or order.")

    rw = ReferralReward(referrer_user_id=referrer.id, referred_user_id=current_user.id, request_id=req.id, reward_amount=200, status="pending")
    db.add(rw)
    db.commit()
    db.refresh(rw)
    return rw


@router.get("/referrals/history")
def my_referral_history(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(ReferralReward).filter(ReferralReward.referrer_user_id == current_user.id).order_by(ReferralReward.created_at.desc()).all()


@router.post("/admin/referrals/{reward_id}/approve")
def approve_referral_reward(reward_id: int, db: Session = Depends(get_db), admin_user: User = Depends(require_admin)):
    rw = db.query(ReferralReward).filter(ReferralReward.id == reward_id).first()
    if not rw:
        raise HTTPException(status_code=404, detail="Referral reward not found")
    rw.status = "approved"
    db.add(AuditLog(admin_email=admin_user.email, request_id=rw.request_id, action="APPROVE_REFERRAL_REWARD", details=f"Approved ₹{rw.reward_amount} for referrer_id={rw.referrer_user_id}"))
    db.commit()
    db.refresh(rw)
    return rw


# ─── Module 8: Institutional Portal ───────────────────────────────────────────

@router.post("/growth/institutional-enquiries", status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")
def submit_institutional_enquiry(request: FastAPIRequest, payload: InstitutionalCreate, db: Session = Depends(get_db)):
    enq = InstitutionalEnquiry(
        institution_name=sanitize_text(payload.institution_name) or payload.institution_name,
        department=sanitize_text(payload.department) or payload.department,
        contact_name=sanitize_text(payload.contact_name) or payload.contact_name,
        contact_email=payload.contact_email.lower().strip(),
        estimated_volume=payload.estimated_volume,
        requested_services=sanitize_text(payload.requested_services) or payload.requested_services,
        notes=sanitize_text(payload.notes),
    )
    db.add(enq)
    db.commit()
    db.refresh(enq)
    return enq


@router.get("/admin/institutional-enquiries")
def list_institutional_enquiries(db: Session = Depends(get_db), admin_user: User = Depends(require_admin)):
    return db.query(InstitutionalEnquiry).order_by(InstitutionalEnquiry.created_at.desc()).all()


@router.put("/admin/institutional-enquiries/{enq_id}")
def update_institutional_enquiry(enq_id: int, payload: InstitutionalUpdate, db: Session = Depends(get_db), admin_user: User = Depends(require_admin)):
    enq = db.query(InstitutionalEnquiry).filter(InstitutionalEnquiry.id == enq_id).first()
    if not enq:
        raise HTTPException(status_code=404, detail="Institutional enquiry not found")
    enq.status = payload.status
    if payload.quoted_amount is not None:
        enq.quoted_amount = payload.quoted_amount
    db.add(AuditLog(admin_email=admin_user.email, action="UPDATE_INSTITUTIONAL_ENQUIRY", details=f"Enquiry #{enq.id} status={enq.status}"))
    db.commit()
    db.refresh(enq)
    return enq


# ─── Module 9: Configurable Service Packages ──────────────────────────────────

@router.get("/growth/packages")
def get_service_packages(db: Session = Depends(get_db)):
    cfg = _get_pricing_config(db)
    return [
        {
            "key": "article",
            "name": "Essential Language & Article Editing",
            "price_inr": cfg["article_price"],
            "turnaround": "1 day",
            "revision_limit": 1,
            "deliverables": ["Edited PDF & DOCX", "Citation & reference formatting", "Watermarked Page-1 preview"],
            "exclusions": ["Original data collection", "Guaranteed journal acceptance"],
        },
        {
            "key": "journal_paper",
            "name": "Professional Journal Manuscript Formatting",
            "price_inr": cfg["journal_price"],
            "turnaround": "3 days",
            "revision_limit": 2,
            "deliverables": ["2-column IEEE/Springer/Elsevier formatting", "Edited PDF & DOCX", "Methodology & citation alignment"],
            "exclusions": ["Peer review decisions", "Paid journal APC fees"],
        },
        {
            "key": "thesis",
            "name": "Thesis & Dissertation Support",
            "price_inr": None,
            "turnaround": "Custom deadline after review",
            "revision_limit": 2,
            "deliverables": ["Chapter structuring", "University template formatting", "Bibliography alignment"],
            "exclusions": ["Ghostwriting original research"],
        },
        {
            "key": "project",
            "name": "Research Project & Technical Documentation",
            "price_inr": None,
            "turnaround": "Custom deadline after review",
            "revision_limit": 1,
            "deliverables": ["Technical report formatting", "Architecture & methodology review"],
            "exclusions": ["Hardware procurement"],
        },
    ]


# ─── Module 11: Business Intelligence Dashboard ───────────────────────────────

@router.get("/admin/bi/metrics")
def get_bi_metrics(db: Session = Depends(get_db), admin_user: User = Depends(require_admin)):
    visitors = db.query(AnalyticsEvent).filter(AnalyticsEvent.event_name == "page_view").count()
    free_assessments = db.query(AnalyticsEvent).filter(AnalyticsEvent.event_name == "free_assessment").count()
    registrations = db.query(User).count()
    leads_total = db.query(Lead).count()
    qualified_leads = db.query(Lead).filter(Lead.stage.in_(["interested", "quotation_sent", "converted"])).count()
    verified_payments = db.query(Payment).filter(Payment.status == PaymentStatus.VERIFIED).all()
    paid_req_ids = [p.request_id for p in verified_payments]
    paid_customers = db.query(Request.user_id).filter(Request.id.in_(paid_req_ids)).distinct().count() if paid_req_ids else 0
    repeat_customers = db.query(Request.user_id).filter(Request.id.in_(paid_req_ids)).group_by(Request.user_id).having(func.count(Request.id) > 1).count() if paid_req_ids else 0

    gross_rev = sum(p.amount for p in verified_payments)
    refunded_reqs = db.query(Request).filter(Request.status == RequestStatus.REFUNDED).all()
    refunds = sum(r.refund_amount for r in refunded_reqs)
    net_rev = gross_rev - refunds
    aov = round(gross_rev / len(verified_payments), 2) if verified_payments else 0.0
    clv = round(net_rev / paid_customers, 2) if paid_customers else 0.0
    refund_rate = round((len(refunded_reqs) / len(verified_payments)) * 100, 2) if verified_payments else 0.0
    repeat_rate = round((repeat_customers / paid_customers) * 100, 2) if paid_customers else 0.0
    ref_conversions = db.query(ReferralReward).filter(ReferralReward.status.in_(["approved", "paid"])).count()

    return {
        "unique_visitors": visitors,
        "new_registrations": registrations,
        "new_leads": leads_total,
        "qualified_leads": qualified_leads,
        "free_assessment_usage": free_assessments,
        "paid_customers": paid_customers,
        "lead_to_paid_conversion_pct": round((paid_customers / leads_total) * 100, 2) if leads_total else 0.0,
        "customer_acquisition_cost": "unavailable",  # Requires ad-spend tracking integration
        "average_order_value_inr": aov,
        "gross_revenue_inr": gross_rev,
        "net_revenue_inr": net_rev,
        "repeat_purchase_rate_pct": repeat_rate,
        "customer_lifetime_value_inr": clv,
        "refund_rate_pct": refund_rate,
        "referral_conversions": ref_conversions,
        "editorial_turnaround_hours": "unavailable",  # Computed once timestamps across stages accumulate
    }


# ─── Module 12: A/B Experimentation ───────────────────────────────────────────

@router.get("/growth/experiment")
def get_experiment_variant(session_id: str = Query(..., min_length=2, max_length=64)):
    digest = hashlib.sha256(session_id.encode()).hexdigest()
    variant = "B" if int(digest[0], 16) % 2 == 1 else "A"
    return {"experiment": "landing_cta_v1", "variant": variant}
