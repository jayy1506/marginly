from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.deps import get_db
from app.models.commercial import AnalyticsEvent
from app.services import academic_tools

router = APIRouter(prefix="/tools", tags=["academic-tools"])


class TextInput(BaseModel):
    text: str = Field(..., min_length=1, max_length=200000)


class CitationCheckInput(BaseModel):
    body_text: str = Field(..., min_length=1, max_length=200000)
    references_text: str = Field(..., min_length=1, max_length=100000)


class ReadinessReportInput(BaseModel):
    title: str = Field(..., min_length=1, max_length=300)
    abstract: str = Field(..., min_length=1, max_length=20000)
    body_text: str = Field(..., min_length=1, max_length=200000)
    references_text: str = Field("", max_length=100000)
    journal_style: str = Field("IEEE", max_length=40)


@router.post("/word-count")
def word_count(payload: TextInput):
    return academic_tools.analyze_word_and_char_counts(payload.text)


@router.post("/abstract-check")
def abstract_check(payload: TextInput):
    return academic_tools.check_abstract_structure(payload.text)


@router.post("/section-analysis")
def section_analysis(payload: TextInput):
    return academic_tools.analyze_manuscript_sections(payload.text)


@router.post("/duplicate-references")
def duplicate_references(payload: TextInput):
    return academic_tools.detect_duplicate_references(payload.text)


@router.post("/citation-consistency")
def citation_consistency(payload: CitationCheckInput):
    return academic_tools.check_citation_consistency(payload.body_text, payload.references_text)


@router.post("/verify-dois")
def verify_dois(payload: TextInput):
    return academic_tools.verify_dois(payload.text)


@router.post("/readability")
def readability(payload: TextInput):
    return academic_tools.analyze_readability(payload.text)


@router.get("/journal-checklist")
def journal_checklist(style: str = "IEEE"):
    return academic_tools.get_journal_formatting_checklist(style)


@router.post("/statistical-check")
def statistical_check(payload: TextInput):
    return academic_tools.check_statistical_reporting(payload.text)


@router.post("/readiness-report")
def readiness_report(payload: ReadinessReportInput):
    return academic_tools.generate_presubmission_report(
        title=payload.title,
        abstract=payload.abstract,
        body_text=payload.body_text,
        references_text=payload.references_text,
        journal_style=payload.journal_style,
    )


@router.post("/health-check")
def manuscript_health_check(payload: ReadinessReportInput, db: Session = Depends(get_db)):
    """
    Free interactive manuscript health check with transparent deterministic scoring,
    actionable suggestions, limitations, and honest service recommendations.
    """
    report = academic_tools.generate_presubmission_report(
        title=payload.title,
        abstract=payload.abstract,
        body_text=payload.body_text,
        references_text=payload.references_text,
        journal_style=payload.journal_style,
    )

    # Transparent 100-point rubric:
    # 25 pts abstract structure (0..4 -> 0..25), 35 pts section completeness (0..7 -> 0..35),
    # 20 pts reference hygiene (no duplicates/out-of-range), 20 pts statistical reporting
    abs_hits = sum(1 for v in report["abstract_check"]["components_detected"].values() if v)
    sec_hits = sum(1 for v in report["section_analysis"]["sections_detected"].values() if v)
    stat_hits = sum(1 for v in report["statistical_reporting"]["checks"].values() if v)

    abs_score = round((abs_hits / 4.0) * 25)
    sec_score = round((sec_hits / 7.0) * 35)
    ref_penalty = min(20, report["duplicate_references"]["duplicate_count"] * 5 + len(report["citation_consistency"]["out_of_range_citations"]) * 5)
    ref_score = 20 - ref_penalty
    stat_score = round((stat_hits / 5.0) * 20)
    total_score = abs_score + sec_score + ref_score + stat_score

    suggestions = []
    if report["section_analysis"]["missing_sections"]:
        suggestions.append(f"Add or clearly label missing sections: {', '.join(report['section_analysis']['missing_sections'])}.")
    if report["duplicate_references"]["duplicate_count"] > 0:
        suggestions.append(f"Remove {report['duplicate_references']['duplicate_count']} duplicate reference(s).")
    if report["citation_consistency"]["out_of_range_citations"]:
        suggestions.append(f"Fix out-of-range numeric citations: {report['citation_consistency']['out_of_range_citations']}.")
    if abs_hits < 4:
        suggestions.append("Strengthen your abstract to explicitly cover objective, methods, results, and conclusion.")

    wc = report["word_counts"]["word_count"]
    if wc > 6000 or sec_hits >= 5:
        rec = {"service": "journal_paper", "label": "Journal Paper Formatting & Review", "price_inr": 3000}
    else:
        rec = {"service": "article", "label": "Research Article Editing & Formatting", "price_inr": 1000}

    db.add(AnalyticsEvent(event_name="free_assessment", service_type=rec["service"]))
    db.commit()

    return {
        "overall_score": total_score,
        "breakdown": {
            "abstract_structure_25": abs_score,
            "section_completeness_35": sec_score,
            "reference_hygiene_20": ref_score,
            "statistical_reporting_20": stat_score,
        },
        "scoring_methodology": "Deterministic rubric: 25% abstract structure, 35% IMRaD section completeness, 20% reference/citation consistency, 20% statistical reporting keywords.",
        "suggestions": suggestions or ["Manuscript structure and reference hygiene look solid for preliminary screening."],
        "recommended_service": rec,
        "details": report,
    }
