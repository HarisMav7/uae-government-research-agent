"""Convert fetched HTML into clean document text.

The first u.ae Visit Visa page places the page heading in
``main.head-services`` and the body listing in ``main#mainContentContainer``.
Scripts, navigation, and footer chrome are discarded.
"""

from __future__ import annotations

from dataclasses import dataclass
from html import unescape
from html.parser import HTMLParser
from urllib.parse import urljoin

_SKIP_TAGS = frozenset({"script", "style", "noscript", "svg", "path", "nav"})
_BLOCK_TAGS = frozenset(
    {
        "p",
        "div",
        "section",
        "article",
        "li",
        "ul",
        "ol",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "tr",
        "blockquote",
        "br",
        "hr",
    }
)


@dataclass(frozen=True)
class ParsedPage:
    title: str
    text: str


class _PageCleaner(HTMLParser):
    def __init__(self, base_url: str) -> None:
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.title_parts: list[str] = []
        self.body_parts: list[str] = []
        self._in_title = False
        self._skip_depth = 0
        self._main_depth = 0
        self._current_href: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _SKIP_TAGS:
            self._skip_depth += 1
            return
        if tag == "title":
            self._in_title = True
            return
        if self._skip_depth:
            return
        if tag == "main":
            self._main_depth += 1
        if self._main_depth == 0:
            return
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self._current_href = urljoin(self.base_url, href)
        if tag in _BLOCK_TAGS:
            self.body_parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIP_TAGS and self._skip_depth:
            self._skip_depth -= 1
            return
        if tag == "title":
            self._in_title = False
            return
        if self._skip_depth:
            return
        if tag == "a":
            self._current_href = None
        if tag == "main" and self._main_depth:
            self._main_depth -= 1
            self.body_parts.append("\n")
        if self._main_depth and tag in _BLOCK_TAGS:
            self.body_parts.append("\n")

    def handle_data(self, data: str) -> None:
        text = unescape(data)
        if self._in_title:
            self.title_parts.append(text)
            return
        if self._skip_depth or self._main_depth == 0:
            return
        stripped = " ".join(text.split())
        if not stripped:
            return
        if self._current_href:
            self.body_parts.append(f"{stripped} ({self._current_href})")
        else:
            self.body_parts.append(stripped)
        self.body_parts.append(" ")


def parse_html(html: str, *, base_url: str) -> ParsedPage:
    """Extract title and main textual content from HTML."""
    cleaner = _PageCleaner(base_url)
    cleaner.feed(html)
    cleaner.close()
    title = " ".join("".join(cleaner.title_parts).split())
    text = _normalize_text("".join(cleaner.body_parts))
    return ParsedPage(title=title, text=text)


def _normalize_text(text: str) -> str:
    lines = [" ".join(line.split()) for line in text.splitlines()]
    compact = [line for line in lines if line]
    return "\n".join(compact)
