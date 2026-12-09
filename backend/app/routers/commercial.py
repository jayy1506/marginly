import csv
import io
import json
import logging
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db, require_admin
from app.core.sanitizer import sanitize_csv_cell, sanitize_text
from app.core.state_machine import validate_status_transition
from app.models.audit import AuditLog
from app.models.commercial import (
    AnalyticsEvent,
    Coupon,
    Expense,
    FeedbackSurvey,
    Notification,
    Referral,
    SupportTicket,
)
from app.models.payment import Payment, PaymentStatus
from app.models.request import Request, RequestStatus, ServiceType
from app.models.setting import SystemSetting
from app.models.user import User, UserRole

logger = logging.getLogger("marginly.commercial")
router = APIRouter(tags=["commercial"])


def _utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


# ─── Schemas ──────────────────────────────────────────────────────────────────

class CouponCreate(BaseModel):
    code: str = Field(..., min_length=3, max_length=40)
    discount_type: str = Field(..., pattern="^(percent|fixed)$")
    discount_value: int = Field(..., gt=0)
    min_order_value: int = Field(0, ge=0)
    max_uses: int | None = Field(None, gt=0)
    expires_at: datetime | None = None


class CouponValidateInput(BaseModel):
    code: str = Field(..., min_length=2, max_length=40)
    order_amount: int = Field(..., gt=0)


class PricingUpdate(BaseModel):
    article_price: int = Field(1000, gt=0)
    journal_price: int = Field(3000, gt=0)
    tax_rate_percent: float = Field(0.0, ge=0.0, le=50.0)


class ExpenseCreate(BaseModel):
    description: str = Field(..., min_length=2, max_length=255)
    category: str = Field(..., min_length=2, max_length=64)
    amount: int = Field(..., gt=0)
    expense_date: str = Field(..., min_length=8, max_length=20)


class TicketCreate(BaseModel):
    request_id: int | None = None
    subject: str = Field(..., min_length=3, max_length=200)
    message: str = Field(..., min_length=5, max_length=4000)


class TicketReply(BaseModel):
    reply: str = Field(..., min_length=2, max_length=4000)
    status: str = Field("replied", pattern="^(replied|resolved)$")


class FeedbackCreate(BaseModel):
    request_id: int
    rating: int = Field(..., ge=1, le=5)
    comment: str | None = Field(None, max_length=2000)
    marketing_consent: bool = False


class RevisionRequestInput(BaseModel):
    notes: str = Field(..., min_length=5, max_length=2000)


class RefundInput(BaseModel):
    amount: int = Field(..., gt=0)
    reason: str = Field(..., min_length=5, max_length=500)


class AnalyticsEventInput(BaseModel):
    event_name: str = Field(..., min_length=2, max_length=64)
    service_type: str | None = Field(None, max_length=32)
    source: str | None = Field(None, max_length=64)
    session_id: str | None = Field(None, max_length=64)


class FeatureFlagsUpdate(BaseModel):
    maintenance_mode: bool = False
    enable_coupons: bool = True
    enable_referrals: bool = True
    enable_academic_tools: bool = True


class PreferencesUpdate(BaseModel):
    marketing_consent: bool


# ─── Pricing & Coupons (Mission 6) ────────────────────────────────────────────

def _get_pricing_config(db: Session) -> dict:
    setting = db.query(SystemSetting).filter(SystemSetting.key == "pricing_config").first()
    if setting:
        try:
            return json.loads(setting.value)
        except Exception as exc:
            logger.warning("Failed to parse pricing_config JSON: %s", exc)
    return {"article_price": 1000, "journal_price": 3000, "tax_rate_percent": 0.0}


@router.get("/pricing")
def get_public_pricing(db: Session = Depends(get_db)):
    cfg = _get_pricing_config(db)
    return {
        "article": {"price": cfg["article_price"], "turnaround_days": 1, "currency": "INR"},
        "journal_paper": {"price": cfg["journal_price"], "turnaround_days": 3, "currency": "INR"},
        "thesis": {"price": None, "note": "Custom quote after editorial review", "currency": "INR"},
        "project": {"price": None, "note": "Custom quote after editorial review", "currency": "INR"},
        "tax_rate_percent": cfg.get("tax_rate_percent", 0.0),
    }


@router.put("/admin/pricing")
def update_pricing(payload: PricingUpdate, db: Session = Depends(get_db), admin_user: User = Depends(require_admin)):
    val = json.dumps(payload.model_dump())
    s = db.query(SystemSetting).filter(SystemSetting.key == "pricing_config").first()
    if not s:
        db.add(SystemSetting(key="pricing_config", value=val))
    else:
        s.value = val
    db.add(AuditLog(admin_email=admin_user.email, action="UPDATE_PRICING", details=val))
    db.commit()
    return payload.model_dump()


def _compute_coupon_discount(coupon: Coupon, order_amount: int) -> int:
    if not coupon.active:
        raise HTTPException(status_code=400, detail="Coupon is inactive.")
    if coupon.expires_at and _utcnow_naive() > coupon.expires_at:
        raise HTTPException(status_code=400, detail="Coupon has expired.")
    if coupon.max_uses is not None and coupon.current_uses >= coupon.max_uses:
        raise HTTPException(status_code=400, detail="Coupon usage limit reached.")
    if order_amount < coupon.min_order_value:
        raise HTTPException(status_code=400, detail=f"Minimum order value ₹{coupon.min_order_value} required.")
    if coupon.discount_type == "percent":
        discount = int(round(order_amount * (min(coupon.discount_value, 90) / 100.0)))
    else:
        discount = min(coupon.discount_value, order_amount - 1)
    return max(0, discount)


@router.post("/coupons/validate")
def validate_coupon(payload: CouponValidateInput, db: Session = Depends(get_db)):
    code_clean = payload.code.strip().upper()
    coupon = db.query(Coupon).filter(Coupon.code == code_clean).first()
    if not coupon:
        raise HTTPException(status_code=404, detail="Coupon code not found.")
    discount = _compute_coupon_discount(coupon, payload.order_amount)
    return {
        "valid": True,
        "code": coupon.code,
        "discount_amount": discount,
        "final_amount": max(1, payload.order_amount - discount),
    }


@router.post("/requests/{id}/apply-coupon")
def apply_coupon_to_request(
    id: int,
    payload: CouponValidateInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    req = db.query(Request).filter(Request.id == id).first()
    if not req or (req.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(status_code=404, detail="Request not found")
    if req.status not in (RequestStatus.SUBMITTED, RequestStatus.APPROVED, RequestStatus.QUOTED, RequestStatus.IN_PROGRESS, RequestStatus.READY):
        raise HTTPException(status_code=400, detail="Coupon cannot be applied in current order state.")
    if req.coupon_code:
        raise HTTPException(status_code=400, detail="A coupon has already been applied to this order.")
    if not req.price or req.price <= 0:
        raise HTTPException(status_code=400, detail="Order price must be set before applying a coupon.")

    code_clean = payload.code.strip().upper()
    c_query = db.query(Coupon).filter(Coupon.code == code_clean)
    if db.bind and db.bind.dialect.name == "postgresql":
        c_query = c_query.with_for_update()
    coupon = c_query.first()
    if not coupon:
        raise HTTPException(status_code=404, detail="Coupon code not found.")

    discount = _compute_coupon_discount(coupon, req.price)
    req.coupon_code = coupon.code
    req.discount_amount = discount
    req.price = max(1, req.price - discount)
    coupon.current_uses += 1

    db.add(AuditLog(admin_email=current_user.email, request_id=req.id, action="APPLY_COUPON", details=f"Applied {coupon.code} (-₹{discount})"))
    db.commit()
    return {"request_id": req.id, "coupon_code": coupon.code, "discount_amount": discount, "new_price": req.price}


@router.get("/admin/coupons")
def list_coupons(db: Session = Depends(get_db), admin_user: User = Depends(require_admin)):
    return db.query(Coupon).order_by(Coupon.created_at.desc()).all()


@router.post("/admin/coupons", status_code=status.HTTP_201_CREATED)
def create_coupon(payload: CouponCreate, db: Session = Depends(get_db), admin_user: User = Depends(require_admin)):
    code_clean = payload.code.strip().upper()
    if db.query(Coupon).filter(Coupon.code == code_clean).first():
        raise HTTPException(status_code=409, detail="Coupon code already exists.")
    c = Coupon(
        code=code_clean,
        discount_type=payload.discount_type,
        discount_value=payload.discount_value,
        min_order_value=payload.min_order_value,
        max_uses=payload.max_uses,
        expires_at=payload.expires_at,
    )
    db.add(c)
    db.add(AuditLog(admin_email=admin_user.email, action="CREATE_COUPON", details=f"Created coupon {code_clean}"))
    db.commit()
    db.refresh(c)
    return c


@router.delete("/admin/coupons/{coupon_id}")
def deactivate_coupon(coupon_id: int, db: Session = Depends(get_db), admin_user: User = Depends(require_admin)):
    c = db.query(Coupon).filter(Coupon.id == coupon_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Coupon not found")
    c.active = False
    db.commit()
    return {"status": "deactivated"}


# ─── Financial Management (Mission 5) ─────────────────────────────────────────

@router.get("/admin/finance/summary")
def get_finance_summary(db: Session = Depends(get_db), admin_user: User = Depends(require_admin)):
    verified_payments = db.query(Payment).filter(Payment.status == PaymentStatus.VERIFIED).all()
    pending_payments = db.query(Payment).filter(Payment.status == PaymentStatus.SUBMITTED).all()
    refunded_reqs = db.query(Request).filter(Request.status == RequestStatus.REFUNDED).all()
    expenses = db.query(Expense).all()
    quoted_reqs = db.query(Request).filter(Request.status.in_([RequestStatus.QUOTED, RequestStatus.READY])).all()

    gross_revenue = sum(p.amount for p in verified_payments)
    pending_amount = sum(p.amount for p in pending_payments)
    total_refunds = sum(r.refund_amount for r in refunded_reqs)
    total_expenses = sum(e.amount for e in expenses)
    net_revenue = gross_revenue - total_refunds
    estimated_profit = net_revenue - total_expenses
    aov = round(gross_revenue / len(verified_payments), 2) if verified_payments else 0.0

    by_service: dict[str, int] = {}
    monthly: dict[str, int] = {}
    for p in verified_payments:
        req = p.request
        if req:
            st = req.service_type.value
            by_service[st] = by_service.get(st, 0) + p.amount
        dt = p.verified_at or p.created_at
        ym = dt.strftime("%Y-%m")
        monthly[ym] = monthly.get(ym, 0) + p.amount

    return {
        "gross_revenue": gross_revenue,
        "verified_payments_count": len(verified_payments),
        "pending_payments_amount": pending_amount,
        "pending_payments_count": len(pending_payments),
        "refunds_total": total_refunds,
        "net_revenue": net_revenue,
        "operating_expenses": total_expenses,
        "estimated_profit": estimated_profit,
        "average_order_value": aov,
        "outstanding_quotations_amount": sum(r.price or 0 for r in quoted_reqs),
        "outstanding_quotations_count": len(quoted_reqs),
        "revenue_by_service": by_service,
        "monthly_revenue": monthly,
    }


@router.get("/admin/finance/expenses")
def list_expenses(db: Session = Depends(get_db), admin_user: User = Depends(require_admin)):
    return db.query(Expense).order_by(Expense.created_at.desc()).limit(200).all()


@router.post("/admin/finance/expenses", status_code=status.HTTP_201_CREATED)
def add_expense(payload: ExpenseCreate, db: Session = Depends(get_db), admin_user: User = Depends(require_admin)):
    exp = Expense(
        description=sanitize_text(payload.description) or payload.description,
        category=sanitize_text(payload.category) or payload.category,
        amount=payload.amount,
        expense_date=payload.expense_date,
        created_by=admin_user.email,
    )
    db.add(exp)
    db.add(AuditLog(admin_email=admin_user.email, action="ADD_EXPENSE", details=f"{exp.category}: ₹{exp.amount}"))
    db.commit()
    db.refresh(exp)
    return exp


@router.get("/admin/finance/export.csv")
def export_transactions_csv(db: Session = Depends(get_db), admin_user: User = Depends(require_admin)):
    payments = db.query(Payment).order_by(Payment.created_at.desc()).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["PaymentID", "RequestID", "OrderRef", "InvoiceNumber", "UTR", "AmountINR", "Status", "CreatedAt", "VerifiedAt"])
    for p in payments:
        req = p.request
        writer.writerow([
            p.id,
            p.request_id,
            sanitize_csv_cell(req.order_ref if req else ""),
            sanitize_csv_cell(req.invoice_number if req else ""),
            sanitize_csv_cell(p.utr),
            p.amount,
            p.status.value,
            p.created_at.isoformat(),
            p.verified_at.isoformat() if p.verified_at else "",
        ])
    buf.seek(0)
    return StreamingResponse(
        io.BytesIO(buf.getvalue().encode("utf-8")),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="marginly_transactions.csv"'},
    )


@router.get("/requests/{id}/receipt")
def get_payment_receipt(id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    req = db.query(Request).filter(Request.id == id).first()
    if not req or (req.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(status_code=404, detail="Request not found")
    if not req.payment or req.payment.status != PaymentStatus.VERIFIED:
        raise HTTPException(status_code=403, detail="Receipt is available only after payment verification.")

    if not req.invoice_number:
        req.invoice_number = f"INV-{req.order_ref}"
        db.commit()

    return {
        "invoice_number": req.invoice_number,
        "order_ref": req.order_ref,
        "title": req.title,
        "service_type": req.service_type.value,
        "utr": req.payment.utr,
        "amount_paid": req.payment.amount,
        "discount_amount": req.discount_amount,
        "tax_amount": req.tax_amount,
        "currency": "INR",
        "verified_at": req.payment.verified_at,
        "issued_by": "Marginly Academic Editorial Services",
    }


# ─── Order Lifecycle Extensions: Revision, Cancel, Complete, Refund ───────────

@router.post("/requests/{id}/revision")
def request_revision(id: int, payload: RevisionRequestInput, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    req = db.query(Request).filter(Request.id == id).first()
    if not req or (req.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(status_code=404, detail="Request not found")
    validate_status_transition(req.status, RequestStatus.REVISION_REQUESTED)
    req.status = RequestStatus.REVISION_REQUESTED
    clean_notes = sanitize_text(payload.notes) or payload.notes
    db.add(AuditLog(admin_email=current_user.email, request_id=req.id, action="REVISION_REQUESTED", details=clean_notes))
    db.commit()
    return {"status": req.status.value, "order_ref": req.order_ref}


@router.post("/requests/{id}/cancel")
def cancel_request(id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    req = db.query(Request).filter(Request.id == id).first()
    if not req or (req.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(status_code=404, detail="Request not found")
    validate_status_transition(req.status, RequestStatus.CANCELLED)
    req.status = RequestStatus.CANCELLED
    db.add(AuditLog(admin_email=current_user.email, request_id=req.id, action="CANCEL_REQUEST", details="Cancelled prior to payment"))
    db.commit()
    return {"status": req.status.value, "order_ref": req.order_ref}


@router.post("/requests/{id}/complete")
def complete_request(id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    req = db.query(Request).filter(Request.id == id).first()
    if not req or (req.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(status_code=404, detail="Request not found")
    validate_status_transition(req.status, RequestStatus.COMPLETED)
    req.status = RequestStatus.COMPLETED
    db.add(AuditLog(admin_email=current_user.email, request_id=req.id, action="COMPLETE_REQUEST", details="Order marked completed"))
    db.commit()
    return {"status": req.status.value, "order_ref": req.order_ref}


@router.post("/admin/requests/{id}/refund")
def process_refund(id: int, payload: RefundInput, db: Session = Depends(get_db), admin_user: User = Depends(require_admin)):
    req = db.query(Request).filter(Request.id == id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")
    if req.status in (RequestStatus.PAID, RequestStatus.DELIVERED, RequestStatus.REVISION_REQUESTED):
        validate_status_transition(req.status, RequestStatus.REFUND_PENDING)
        req.status = RequestStatus.REFUND_PENDING
    validate_status_transition(req.status, RequestStatus.REFUNDED)
    if req.price and payload.amount > req.price:
        raise HTTPException(status_code=400, detail="Refund amount cannot exceed order price.")
    req.status = RequestStatus.REFUNDED
    req.refund_amount = payload.amount
    req.refund_reason = sanitize_text(payload.reason) or payload.reason
    db.add(AuditLog(admin_email=admin_user.email, request_id=req.id, action="REFUND_PROCESSED", details=f"Refunded ₹{payload.amount}: {req.refund_reason}"))
    db.commit()
    return {"status": req.status.value, "refund_amount": req.refund_amount}


# ─── Retention: Notifications, Referrals, Feedback, Tickets, Account ──────────

@router.get("/notifications")
def get_my_notifications(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Notification).filter(Notification.user_id == current_user.id).order_by(Notification.created_at.desc()).limit(50).all()


@router.post("/notifications/{id}/read")
def mark_notification_read(id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    n = db.query(Notification).filter(Notification.id == id, Notification.user_id == current_user.id).first()
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found")
    n.is_read = True
    db.commit()
    return {"is_read": True}


@router.get("/referrals/me")
def get_my_referral(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if not current_user.referral_code:
        current_user.referral_code = f"MRG-{uuid.uuid4().hex[:6].upper()}"
        db.commit()
    count = db.query(Referral).filter(Referral.referrer_user_id == current_user.id).count()
    return {"referral_code": current_user.referral_code, "referred_count": count}


@router.post("/feedback", status_code=status.HTTP_201_CREATED)
def submit_feedback(payload: FeedbackCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    req = db.query(Request).filter(Request.id == payload.request_id, Request.user_id == current_user.id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")
    if db.query(FeedbackSurvey).filter(FeedbackSurvey.request_id == req.id).first():
        raise HTTPException(status_code=409, detail="Feedback already submitted for this order.")
    fb = FeedbackSurvey(
        user_id=current_user.id,
        request_id=req.id,
        rating=payload.rating,
        comment=sanitize_text(payload.comment),
        marketing_consent=payload.marketing_consent,
    )
    current_user.marketing_consent = payload.marketing_consent
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return fb


@router.get("/feedback/public")
def get_public_feedback(db: Session = Depends(get_db)):
    items = (
        db.query(FeedbackSurvey)
        .filter(FeedbackSurvey.marketing_consent.is_(True), FeedbackSurvey.rating >= 4, FeedbackSurvey.comment.isnot(None))
        .order_by(FeedbackSurvey.created_at.desc())
        .limit(6)
        .all()
    )
    return [{"rating": f.rating, "comment": f.comment, "created_at": f.created_at} for f in items]


@router.post("/tickets", status_code=status.HTTP_201_CREATED)
def create_ticket(payload: TicketCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if payload.request_id:
        req = db.query(Request).filter(Request.id == payload.request_id, Request.user_id == current_user.id).first()
        if not req:
            raise HTTPException(status_code=404, detail="Associated request not found")
    t = SupportTicket(
        user_id=current_user.id,
        request_id=payload.request_id,
        subject=sanitize_text(payload.subject) or payload.subject,
        message=sanitize_text(payload.message) or payload.message,
    )
    db.add(t)
    db.commit()
    db.refresh(t)
    return t


@router.get("/tickets/me")
def list_my_tickets(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(SupportTicket).filter(SupportTicket.user_id == current_user.id).order_by(SupportTicket.created_at.desc()).all()


@router.get("/admin/tickets")
def admin_list_tickets(db: Session = Depends(get_db), admin_user: User = Depends(require_admin)):
    return db.query(SupportTicket).order_by(SupportTicket.created_at.desc()).limit(200).all()


@router.post("/admin/tickets/{ticket_id}/reply")
def admin_reply_ticket(ticket_id: int, payload: TicketReply, db: Session = Depends(get_db), admin_user: User = Depends(require_admin)):
    t = db.query(SupportTicket).filter(SupportTicket.id == ticket_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Ticket not found")
    t.admin_reply = sanitize_text(payload.reply) or payload.reply
    t.status = payload.status
    db.commit()
    db.refresh(t)
    return t


@router.put("/auth/preferences")
def update_preferences(payload: PreferencesUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    current_user.marketing_consent = payload.marketing_consent
    db.commit()
    return {"marketing_consent": current_user.marketing_consent}


@router.post("/auth/delete-account")
def request_account_deletion(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    current_user.is_deleted = True
    current_user.marketing_consent = False
    current_user.name = "Deleted Author"
    db.add(AuditLog(admin_email="system@marginly.com", action="ACCOUNT_DELETION", details=f"User ID {current_user.id} requested deletion"))
    db.commit()
    return {"status": "deletion_recorded"}


# ─── Privacy-Conscious Product Analytics (Mission 8) ──────────────────────────

@router.post("/analytics/event", status_code=status.HTTP_202_ACCEPTED)
def record_analytics_event(payload: AnalyticsEventInput, db: Session = Depends(get_db)):
    ev = AnalyticsEvent(
        event_name=sanitize_text(payload.event_name) or payload.event_name,
        service_type=sanitize_text(payload.service_type),
        source=sanitize_text(payload.source),
        session_id=sanitize_text(payload.session_id),
    )
    db.add(ev)
    db.commit()
    return {"recorded": True}


@router.get("/admin/analytics/funnel")
def get_analytics_funnel(db: Session = Depends(get_db), admin_user: User = Depends(require_admin)):
    visitors = db.query(AnalyticsEvent).filter(AnalyticsEvent.event_name == "page_view").count()
    registrations = db.query(User).count()
    submissions = db.query(Request).count()
    verified_payments = db.query(Payment).filter(Payment.status == PaymentStatus.VERIFIED).count()

    repeat_rows = db.query(Request.user_id).group_by(Request.user_id).having(func.count(Request.id) > 1).all()
    service_counts = {
        st.value: db.query(Request).filter(Request.service_type == st).count()
        for st in ServiceType
    }
    return {
        "visitors": visitors,
        "registrations": registrations,
        "completed_submissions": submissions,
        "verified_payments": verified_payments,
        "repeat_customers": len(repeat_rows),
        "conversion_rate_percent": round((verified_payments / submissions) * 100, 2) if submissions else 0.0,
        "service_popularity": service_counts,
    }


# ─── Feature Flags & Maintenance Mode (Mission 11) ────────────────────────────

@router.get("/feature-flags")
def get_feature_flags(db: Session = Depends(get_db)):
    s = db.query(SystemSetting).filter(SystemSetting.key == "feature_flags").first()
    if s:
        try:
            return json.loads(s.value)
        except Exception as exc:
            logger.warning("Failed to parse feature_flags JSON: %s", exc)
    return {"maintenance_mode": False, "enable_coupons": True, "enable_referrals": True, "enable_academic_tools": True}


@router.put("/admin/feature-flags")
def update_feature_flags(payload: FeatureFlagsUpdate, db: Session = Depends(get_db), admin_user: User = Depends(require_admin)):
    val = json.dumps(payload.model_dump())
    s = db.query(SystemSetting).filter(SystemSetting.key == "feature_flags").first()
    if not s:
        db.add(SystemSetting(key="feature_flags", value=val))
    else:
        s.value = val
    db.add(AuditLog(admin_email=admin_user.email, action="UPDATE_FEATURE_FLAGS", details=val))
    db.commit()
    return payload.model_dump()
