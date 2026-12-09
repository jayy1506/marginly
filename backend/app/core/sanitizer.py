import html
import re

# Simple, high-performance HTML/script tag sanitizer
TAG_RE = re.compile(r"<[^>]+>")
EVENT_RE = re.compile(r"on\w+\s*=", re.IGNORECASE)
JAVASCRIPT_RE = re.compile(r"javascript\s*:", re.IGNORECASE)

def sanitize_text(text: str | None) -> str | None:
    """
    Sanitizes user input by stripping HTML tags and dangerous JavaScript URI/event patterns.
    Protects against Stored and Reflected Cross-Site Scripting (XSS).
    """
    if text is None:
        return None
    cleaned = TAG_RE.sub("", text)
    cleaned = EVENT_RE.sub("blocked_event=", cleaned)
    cleaned = JAVASCRIPT_RE.sub("blocked_protocol:", cleaned)
    return html.escape(cleaned.strip())


def sanitize_csv_cell(value: object) -> str:
    """Neutralizes spreadsheet formula injection in exported CSV cells."""
    if value is None:
        return ""
    s = str(value)
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{s}"
    return s
