import math
import re
from collections import Counter

_WORD_RE = re.compile(r"[^\W_]+(?:['-][^\W_]+)*", re.UNICODE)
_SENTENCE_RE = re.compile(r"[.!?]+(?:\s+|$)")
_DOI_RE = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Za-z0-9]+\b")
_NUMERIC_CITE_RE = re.compile(r"\[(\d+(?:\s*[-,]\s*\d+)*)\]")
_AUTHOR_YEAR_CITE_RE = re.compile(r"\(([A-Z][A-Za-z'-]+(?:\s+et\s+al\.)?),?\s*(\d{4}[a-z]?)\)")

_EXPECTED_SECTIONS = [
    ("abstract", ["abstract"]),
    ("introduction", ["introduction", "background"]),
    ("methods", ["methods", "methodology", "materials and methods", "experimental"]),
    ("results", ["results", "findings"]),
    ("discussion", ["discussion"]),
    ("conclusion", ["conclusion", "conclusions"]),
    ("references", ["references", "bibliography", "works cited"]),
]


def _count_syllables(word: str) -> int:
    word = word.lower().strip("'-")
    if not word:
        return 1
    vowels = "aeiouy"
    count = 0
    prev_vowel = False
    for ch in word:
        is_v = ch in vowels
        if is_v and not prev_vowel:
            count += 1
        prev_vowel = is_v
    if word.endswith("e") and count > 1:
        count -= 1
    return max(1, count)


def analyze_word_and_char_counts(text: str) -> dict:
    words = _WORD_RE.findall(text)
    sentences = [s for s in _SENTENCE_RE.split(text.strip()) if s.strip()]
    paragraphs = [p for p in text.splitlines() if p.strip()]
    return {
        "word_count": len(words),
        "char_count_with_spaces": len(text),
        "char_count_no_spaces": len(re.sub(r"\s+", "", text)),
        "sentence_count": len(sentences),
        "paragraph_count": len(paragraphs),
        "estimated_reading_minutes": round(len(words) / 220.0, 2) if words else 0.0,
    }


def check_abstract_structure(abstract: str) -> dict:
    words = _WORD_RE.findall(abstract)
    lower = abstract.lower()
    components = {
        "background_or_objective": any(k in lower for k in ("objective", "aim", "purpose", "background", "study investigates", "we propose")),
        "methods": any(k in lower for k in ("method", "using", "dataset", "survey", "experiment", "analyzed", "cohort", "sample")),
        "results": any(k in lower for k in ("result", "found", "showed", "demonstrated", "achieved", "significant", "%", "p <", "p=")),
        "conclusion": any(k in lower for k in ("conclu", "implication", "suggest", "indicate", "therefore")),
    }
    score = sum(1 for v in components.values() if v)
    return {
        "word_count": len(words),
        "within_standard_limit_150_300": 150 <= len(words) <= 300,
        "components_detected": components,
        "structure_score": f"{score}/4",
        "limitation": "Heuristic keyword check only; does not evaluate scientific validity.",
    }


def analyze_manuscript_sections(text: str) -> dict:
    lines = [ln.strip().lower() for ln in text.splitlines() if ln.strip()]
    detected = {}
    for canonical, aliases in _EXPECTED_SECTIONS:
        found = any(
            any(ln == alias or ln.startswith(f"{alias}:") or re.match(rf"^\d+\.?\s*{re.escape(alias)}\b", ln) for alias in aliases)
            for ln in lines
        )
        detected[canonical] = found
    missing = [k for k, v in detected.items() if not v]
    return {
        "sections_detected": detected,
        "missing_sections": missing,
        "completeness_ratio": f"{len(detected) - len(missing)}/{len(detected)}",
    }


def detect_duplicate_references(references_text: str) -> dict:
    lines = [re.sub(r"^\s*(\[\d+\]|\d+\.)\s*", "", ln.strip()) for ln in references_text.splitlines() if ln.strip()]
    normalized = [re.sub(r"[^a-z0-9]", "", ln.lower()) for ln in lines]
    counts = Counter(normalized)
    duplicates = list(dict.fromkeys(lines[i] for i, norm in enumerate(normalized) if norm and counts[norm] > 1))
    return {
        "total_references": len(lines),
        "duplicate_count": len(duplicates),
        "duplicate_entries": duplicates,
    }


def check_citation_consistency(body_text: str, references_text: str) -> dict:
    ref_lines = [ln.strip() for ln in references_text.splitlines() if ln.strip()]
    num_refs = len(ref_lines)

    cited_nums: set[int] = set()
    for match in _NUMERIC_CITE_RE.findall(body_text):
        for part in match.split(","):
            part = part.strip()
            if "-" in part:
                bounds = [b.strip() for b in part.split("-") if b.strip().isdigit()]
                if len(bounds) == 2:
                    lo, hi = int(bounds[0]), int(bounds[1])
                    if lo <= hi <= 1000:
                        cited_nums.update(range(lo, hi + 1))
            elif part.isdigit():
                cited_nums.add(int(part))

    out_of_range = sorted(n for n in cited_nums if n < 1 or n > num_refs)
    uncited_numbers = sorted(n for n in range(1, num_refs + 1) if n not in cited_nums) if cited_nums else []
    author_year_cites = [f"{a} ({y})" for a, y in _AUTHOR_YEAR_CITE_RE.findall(body_text)]

    return {
        "reference_list_count": num_refs,
        "numeric_citations_found": sorted(cited_nums),
        "out_of_range_citations": out_of_range,
        "uncited_reference_indices": uncited_numbers,
        "author_year_citations_sample": author_year_cites[:25],
        "limitation": "Numeric citation mapping assumes sequentially numbered references [1..N].",
    }


def verify_dois(text: str) -> dict:
    found = list(dict.fromkeys(_DOI_RE.findall(text)))
    results = []
    for doi in found:
        # Strict syntax validation (10.prefix/suffix)
        valid_syntax = bool(re.match(r"^10\.\d{4,9}/\S+$", doi))
        results.append({"doi": doi, "valid_syntax": valid_syntax, "resolver_url": f"https://doi.org/{doi}"})
    return {
        "dois_detected": len(results),
        "results": results,
        "limitation": "Deterministic syntax check only; live Crossref/DOI resolution is not queried automatically.",
    }


def analyze_readability(text: str) -> dict:
    words = _WORD_RE.findall(text)
    sentences = [s for s in _SENTENCE_RE.split(text.strip()) if s.strip()]
    if not words or not sentences:
        return {"flesch_reading_ease": None, "flesch_kincaid_grade": None, "note": "Insufficient text for readability scoring."}

    total_words = len(words)
    total_sentences = len(sentences)
    total_syllables = sum(_count_syllables(w) for w in words)

    asl = total_words / total_sentences
    asw = total_syllables / total_words
    flesch_ease = round(206.835 - (1.015 * asl) - (84.6 * asw), 2)
    fk_grade = round((0.39 * asl) + (11.8 * asw) - 15.59, 2)

    return {
        "flesch_reading_ease": flesch_ease,
        "flesch_kincaid_grade": fk_grade,
        "avg_sentence_length": round(asl, 2),
        "avg_syllables_per_word": round(asw, 2),
        "interpretation": "Academic manuscripts typically score 20-45 on Flesch Reading Ease (graduate/professional level).",
    }


def get_journal_formatting_checklist(journal_style: str = "IEEE") -> dict:
    return {
        "style": journal_style,
        "items": [
            "Title, author affiliations, and corresponding author email formatted per target journal guide",
            "Structured abstract within journal word limit (typically 150-250 words)",
            "Keywords (4-6) aligned with index terms",
            "Figures at >=300 DPI with descriptive captions below",
            "Tables editable with captions above and consistent units",
            f"All in-text citations and bibliography strictly formatted in {journal_style} style",
            "Conflict of interest, funding, and ethics statements included",
        ],
    }


def check_statistical_reporting(text: str) -> dict:
    lower = text.lower()
    checks = {
        "sample_size_reported": bool(re.search(r"\bn\s*=\s*\d+|\bsample size\b", lower)),
        "p_values_reported": bool(re.search(r"\bp\s*[<=>]\s*0?\.\d+", lower)),
        "confidence_intervals_reported": "confidence interval" in lower or "95% ci" in lower,
        "effect_size_reported": any(k in lower for k in ("cohen", "odds ratio", "hazard ratio", "effect size", "r²", "r^2")),
        "software_named": any(k in lower for k in ("spss", "r version", "python", "stata", "sas", "matlab")),
    }
    return {
        "checks": checks,
        "score": f"{sum(1 for v in checks.values() if v)}/{len(checks)}",
        "limitation": "Pattern-based screening; does not verify statistical validity or test assumptions.",
    }


def generate_presubmission_report(title: str, abstract: str, body_text: str, references_text: str, journal_style: str = "IEEE") -> dict:
    return {
        "title": title,
        "word_counts": analyze_word_and_char_counts(body_text),
        "abstract_check": check_abstract_structure(abstract),
        "section_analysis": analyze_manuscript_sections(body_text),
        "duplicate_references": detect_duplicate_references(references_text),
        "citation_consistency": check_citation_consistency(body_text, references_text),
        "doi_verification": verify_dois(references_text + "\n" + body_text),
        "readability": analyze_readability(body_text),
        "statistical_reporting": check_statistical_reporting(body_text),
        "journal_checklist": get_journal_formatting_checklist(journal_style),
        "disclaimer": "Automated deterministic pre-submission screening only. Does not replace human editorial review, peer review, or plagiarism detection.",
    }
