"""HTML parser preserving headings and tabular cell relationships."""

from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path

from ingestion.parsers.base import DocumentParser, clean_cell
from ingestion.schemas import ParsedPage, Table


class _FinancialHtmlParser(HTMLParser):
    """Collect visible text, heading sections, and HTML table cells."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.content: list[str] = []
        self.tables: list[Table] = []
        self._in_table = False
        self._in_cell = False
        self._heading_tag: str | None = None
        self._heading_parts: list[str] = []
        self._cell_parts: list[str] = []
        self._row: list[str] = []
        self._rows: list[tuple[str, ...]] = []
        self.sections: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self._heading_tag = tag
            self._heading_parts = []
        elif tag == "table":
            self._in_table = True
            self._rows = []
        elif tag == "tr" and self._in_table:
            self._row = []
        elif tag in {"th", "td"} and self._in_table:
            self._in_cell = True
            self._cell_parts = []
        elif tag in {"br", "p", "div", "li"} and not self._in_table:
            self.content.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"th", "td"} and self._in_cell:
            self._row.append(clean_cell("".join(self._cell_parts)))
            self._in_cell = False
        elif tag == "tr" and self._in_table and self._row:
            self._rows.append(tuple(self._row))
        elif tag == "table" and self._in_table:
            self._finish_table()
            self._in_table = False
        elif tag == self._heading_tag and self._heading_tag is not None:
            heading = clean_cell("".join(self._heading_parts))
            if heading:
                self.sections.append(heading)
                self.content.append(f"\n{heading}\n")
            self._heading_tag = None

    def handle_data(self, data: str) -> None:
        if self._in_cell:
            self._cell_parts.append(data)
        elif self._heading_tag is not None:
            self._heading_parts.append(data)
        elif not self._in_table:
            self.content.append(data)

    def _finish_table(self) -> None:
        rows = [row for row in self._rows if any(cell for cell in row)]
        if not rows:
            return
        self.tables.append(
            Table(headers=rows[0], rows=tuple(rows[1:]), title=f"Table {len(self.tables) + 1}")
        )


class HtmlParser(DocumentParser):
    """Parse HTML documents into visible text and structured HTML tables."""

    def parse(self, path: Path) -> list[ParsedPage]:
        """Parse one HTML file, retaining table headers and heading context."""
        path = Path(path)
        try:
            html = path.read_text(encoding="utf-8", errors="replace")
            parser = _FinancialHtmlParser()
            parser.feed(html)
            parser.close()
        except OSError as exc:
            raise ValueError(f"Could not read HTML {path}: {exc}") from exc
        section = parser.sections[-1] if parser.sections else None
        return [
            ParsedPage(
                content=" ".join("".join(parser.content).split()),
                tables=tuple(parser.tables),
                section=section,
            )
        ]