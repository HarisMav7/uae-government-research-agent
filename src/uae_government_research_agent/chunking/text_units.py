"""Text splitting helpers shared by chunkers. No external NLP libraries."""

from __future__ import annotations

import re

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")
_URL = re.compile(r"https?://[^\s]+")


def split_paragraphs(text: str) -> list[str]:
    """Paragraphs are blank-line groups, or single non-empty lines if none."""
    stripped = text.strip()
    if not stripped:
        return []
    blocks = re.split(r"\n\s*\n", stripped)
    paragraphs = [" ".join(block.split()) for block in blocks if block.strip()]
    if len(paragraphs) == 1 and "\n" in stripped:
        lines = [line.strip() for line in stripped.splitlines() if line.strip()]
        if len(lines) > 1:
            return lines
    return paragraphs


def split_sentences(text: str) -> list[str]:
    stripped = " ".join(text.split())
    if not stripped:
        return []
    placeholders: list[str] = []

    def _hold(match: re.Match[str]) -> str:
        placeholders.append(match.group(0))
        return f"__URL{len(placeholders) - 1}__"

    protected = _URL.sub(_hold, stripped)
    parts = _SENTENCE_SPLIT.split(protected)
    restored: list[str] = []
    for part in parts:
        item = part.strip()
        if not item:
            continue
        for i, url in enumerate(placeholders):
            item = item.replace(f"__URL{i}__", url)
        restored.append(item)
    return restored or [stripped]


def split_fixed(text: str, size: int, overlap: int = 0) -> list[str]:
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    if size <= 0:
        raise ValueError("size must be positive")
    if overlap < 0 or overlap >= size:
        raise ValueError("overlap must be >= 0 and < size")
    if len(cleaned) <= size:
        return [cleaned]

    chunks: list[str] = []
    start = 0
    length = len(cleaned)
    while start < length:
        end = min(start + size, length)
        if end < length:
            cut = cleaned.rfind(" ", start, end)
            if cut > start:
                end = cut
        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= length:
            break
        next_start = end - overlap if overlap else end
        if next_start <= start:
            next_start = end
        start = next_start
    return chunks


def pack_sentences(sentences: list[str], max_chars: int) -> list[str]:
    if max_chars <= 0:
        raise ValueError("max_chars must be positive")
    packed: list[str] = []
    current: list[str] = []
    current_len = 0
    for sentence in sentences:
        extra = len(sentence) + (1 if current else 0)
        if current and current_len + extra > max_chars:
            packed.append(" ".join(current))
            current = [sentence]
            current_len = len(sentence)
        else:
            current.append(sentence)
            current_len += extra
    if current:
        packed.append(" ".join(current))
    result: list[str] = []
    for item in packed:
        if len(item) <= max_chars:
            result.append(item)
        else:
            result.extend(split_fixed(item, max_chars, 0))
    return result
