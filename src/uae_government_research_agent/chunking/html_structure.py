"""Extract headings, paragraphs, lists, and tables from HTML."""

from __future__ import annotations

from dataclasses import dataclass
from html.parser import HTMLParser

_SKIP = frozenset({"script", "style", "noscript", "svg", "path", "nav", "footer"})
_HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}


@dataclass
class StructuredBlock:
    kind: str
    text: str
    section: str
    heading_level: int | None = None


class _StructureParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks: list[StructuredBlock] = []
        self._skip = 0
        self._heading_path: list[tuple[int, str]] = []
        self._current_heading: list[str] = []
        self._in_heading: int | None = None
        self._paragraph: list[str] = []
        self._list_items: list[str] = []
        self._in_li = False
        self._li_parts: list[str] = []
        self._in_table = 0
        self._table_rows: list[list[str]] = []
        self._row: list[str] = []
        self._cell: list[str] = []
        self._in_cell = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _SKIP:
            self._skip += 1
            return
        if self._skip:
            return
        if tag in _HEADINGS:
            self._flush_paragraph()
            self._in_heading = int(tag[1])
            self._current_heading = []
            return
        if tag == "table":
            self._flush_paragraph()
            self._in_table += 1
            if self._in_table == 1:
                self._table_rows = []
            return
        if self._in_table:
            if tag in {"td", "th"}:
                self._in_cell = True
                self._cell = []
            elif tag == "tr":
                self._row = []
            return
        if tag == "li":
            self._flush_paragraph()
            self._in_li = True
            self._li_parts = []
            return
        if tag in {"p", "div", "section", "article", "br", "hr"}:
            if tag in {"p", "br", "hr"}:
                self._flush_paragraph()

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIP and self._skip:
            self._skip -= 1
            return
        if self._skip:
            return
        if tag in _HEADINGS and self._in_heading is not None:
            heading = " ".join("".join(self._current_heading).split())
            level = self._in_heading
            self._in_heading = None
            self._current_heading = []
            if heading:
                self._heading_path = [
                    item for item in self._heading_path if item[0] < level
                ]
                self._heading_path.append((level, heading))
                self.blocks.append(
                    StructuredBlock(
                        kind="heading",
                        text=heading,
                        section=self._section(),
                        heading_level=level,
                    )
                )
            return
        if self._in_table:
            if tag in {"td", "th"} and self._in_cell:
                self._row.append(" ".join("".join(self._cell).split()))
                self._in_cell = False
                self._cell = []
            elif tag == "tr":
                if any(cell for cell in self._row):
                    self._table_rows.append(self._row)
                self._row = []
            elif tag == "table":
                self._in_table -= 1
                if self._in_table == 0:
                    self._emit_table()
            return
        if tag == "li" and self._in_li:
            item = " ".join("".join(self._li_parts).split())
            if item:
                self._list_items.append(item)
            self._in_li = False
            self._li_parts = []
            return
        if tag in {"ul", "ol"}:
            self._flush_list()
        if tag in {"p", "div", "section", "article"}:
            self._flush_paragraph()

    def handle_data(self, data: str) -> None:
        if self._skip:
            return
        if self._in_heading is not None:
            self._current_heading.append(data)
            return
        if self._in_cell:
            self._cell.append(data)
            return
        if self._in_li:
            self._li_parts.append(data)
            return
        if self._in_table:
            return
        self._paragraph.append(data)

    def close(self) -> None:
        self._flush_paragraph()
        self._flush_list()
        if self._in_table and self._table_rows:
            self._emit_table()
        super().close()

    def _section(self) -> str:
        return " > ".join(name for _, name in self._heading_path)

    def _flush_paragraph(self) -> None:
        text = " ".join("".join(self._paragraph).split())
        self._paragraph = []
        if text:
            self.blocks.append(
                StructuredBlock(kind="paragraph", text=text, section=self._section())
            )

    def _flush_list(self) -> None:
        if not self._list_items:
            return
        text = "\n".join(f"- {item}" for item in self._list_items)
        self.blocks.append(
            StructuredBlock(kind="list", text=text, section=self._section())
        )
        self._list_items = []

    def _emit_table(self) -> None:
        if not self._table_rows:
            return
        lines = [" | ".join(row) for row in self._table_rows]
        self.blocks.append(
            StructuredBlock(
                kind="table",
                text="\n".join(lines),
                section=self._section(),
            )
        )
        self._table_rows = []


def parse_html_blocks(html: str) -> list[StructuredBlock]:
    parser = _StructureParser()
    parser.feed(html)
    parser.close()
    return parser.blocks


def blocks_from_text(text: str) -> list[StructuredBlock]:
    """Infer weak section structure from cleaned text when HTML is absent."""
    from uae_government_research_agent.chunking.text_units import split_paragraphs

    blocks: list[StructuredBlock] = []
    section = ""
    for paragraph in split_paragraphs(text):
        if _looks_like_heading(paragraph):
            section = paragraph
            blocks.append(
                StructuredBlock(kind="heading", text=paragraph, section=section, heading_level=2)
            )
        else:
            blocks.append(
                StructuredBlock(kind="paragraph", text=paragraph, section=section)
            )
    return blocks


def _looks_like_heading(text: str) -> bool:
    if len(text) > 80:
        return False
    if text.endswith((".", "?", "!")):
        return False
    if "://" in text:
        return False
    words = text.split()
    return 1 <= len(words) <= 12
