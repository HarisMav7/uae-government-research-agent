"""Deterministic extraction of labeled values from official page text."""

from __future__ import annotations

import re

from uae_government_research_agent.mcp.types import StructuredValue

_DURATION = re.compile(
    r"\b(\d+)(?:\s*(?:or|,|&|/|and)\s*(\d+))?\s*(days?|months?|years?)\b",
    re.IGNORECASE,
)
_MONEY = re.compile(
    r"\b(?:AED|Dhs?)\s*[\d,]+(?:\.\d+)?\b",
    re.IGNORECASE,
)


def extract_structured_values(text: str) -> tuple[StructuredValue, ...]:
    """Return values that actually occur in ``text``. Nothing is invented."""
    found: list[StructuredValue] = []
    seen: set[tuple[str, str, str | None]] = set()

    for match in _DURATION.finditer(text):
        unit = match.group(3).lower()
        if unit.endswith("s") and unit[:-1] in {"day", "month", "year"}:
            unit = unit[:-1]
        for raw in (match.group(1), match.group(2)):
            if raw is None:
                continue
            item = StructuredValue(label="duration", value=raw, unit=unit)
            key = (item.label, item.value, item.unit)
            if key not in seen:
                seen.add(key)
                found.append(item)

    for match in _MONEY.finditer(text):
        item = StructuredValue(label="amount", value=match.group(0), unit="AED")
        key = (item.label, item.value, item.unit)
        if key not in seen:
            seen.add(key)
            found.append(item)

    for line in text.splitlines():
        stripped = " ".join(line.split())
        if _looks_like_visa_category(stripped):
            item = StructuredValue(label="visa_category", value=stripped, unit=None)
            key = (item.label, item.value, item.unit)
            if key not in seen:
                seen.add(key)
                found.append(item)

    return tuple(found)


def _looks_like_visa_category(line: str) -> bool:
    lowered = line.lower()
    if "visit visa" not in lowered:
        return False
    if len(line) > 80 or line.endswith("."):
        return False
    if lowered.startswith(("this ", "a ", "an ", "some ", "the ")):
        return False
    return not lowered.startswith("http")
