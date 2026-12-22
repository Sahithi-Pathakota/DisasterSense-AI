"""Transparent keyword baseline for extracting emergency report details."""

import re


HAZARD_RULES = [
    ("Flood", ("flood", "flooding", "inundation")),
    ("Cyclone", ("cyclone", "hurricane", "typhoon")),
    ("Earthquake", ("earthquake", "quake", "tremor")),
    ("Wildfire", ("wildfire", "forest fire", "bushfire")),
    ("Landslide", ("landslide", "mudslide")),
    ("Storm", ("storm", "heavy rainfall", "rainfall", "strong winds")),
]

URGENCY_TERMS = (
    "rescue", "trapped", "injured", "stranded", "evacuation", "evacuate",
    "missing", "casualty", "casualties", "death", "dead", "urgent",
)


def _has_term(text: str, term: str) -> bool:
    return re.search(rf"(?<!\w){re.escape(term)}(?!\w)", text, flags=re.IGNORECASE) is not None


def _extract_location(report: str) -> str:
    # Prefer explicit administrative or settlement names when the report includes them.
    explicit = re.search(
        r"\b(?:in|near|at|around|within)\s+(?:the\s+)?"
        r"((?:Village|District|Ward|City|Town|County|Area)\s+[A-Z0-9][\w-]*(?:\s+[A-Z][\w-]*)?)",
        report,
        flags=re.IGNORECASE,
    )
    if explicit:
        return explicit.group(1).strip().rstrip(".,;:")

    # Otherwise use a short proper-name phrase after a common location preposition.
    named = re.search(
        r"\b(?:in|near|at|around|within)\s+"
        r"([A-Z][a-zA-Z'-]*(?:\s+[A-Z][a-zA-Z'-]*){0,3})",
        report,
    )
    return named.group(1).strip().rstrip(".,;:") if named else "Not identified"


def analyze_emergency_report(report: str) -> dict:
    """Return structured fields using explainable keyword rules, not a model."""
    normalized = " ".join(report.split())
    lowered = normalized.lower()

    disaster_type = "Not identified"
    for label, terms in HAZARD_RULES:
        if any(_has_term(lowered, term) for term in terms):
            disaster_type = label
            break

    matched_keywords = [term for term in URGENCY_TERMS if _has_term(lowered, term)]
    matched_keywords.extend(
        term for term in ("flood", "flooding", "rainfall")
        if _has_term(lowered, term) and term not in matched_keywords
    )

    if any(_has_term(lowered, term) for term in ("multiple deaths", "fatal", "life-threatening", "critically injured")):
        urgency = "Critical"
        reason = "Life-threatening condition reported"
    elif "rescue" in matched_keywords:
        urgency = "High"
        reason = "Rescue required"
    elif "trapped" in matched_keywords:
        urgency = "High"
        reason = "People reported trapped"
    elif "injured" in matched_keywords or "casualties" in matched_keywords or "casualty" in matched_keywords:
        urgency = "High"
        reason = "Injuries reported"
    elif any(term in matched_keywords for term in ("stranded", "evacuation", "evacuate", "missing", "urgent")):
        urgency = "High"
        reason = "Immediate assistance may be needed"
    elif disaster_type != "Not identified":
        urgency = "Medium"
        reason = "Hazard reported; no immediate rescue or injury keyword found"
    else:
        urgency = "Low"
        reason = "No recognized hazard or urgent-assistance keyword found"

    return {
        "disaster_type": disaster_type,
        "location": _extract_location(normalized),
        "urgency": urgency,
        "reason": reason,
        "matched_keywords": matched_keywords,
        "method": "Rule-based keyword baseline",
    }
