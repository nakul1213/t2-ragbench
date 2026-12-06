"""PDF parser with PyMuPDF text and structured table extraction."""

from __future__ import annotations

import logging
from pathlib import Path

import pymupdf

from ingestion.parsers.base import DocumentParser, clean_cell
from ingestion.schemas import ParsedPage, Table

logger = logging.getLogger(__name__)


class PdfParser(DocumentParser):
    """Extract text and detected tables from each PDF page."""

    def parse(self, path: Path) -> list[ParsedPage]:
        """Extract page text and table rows while retaining page boundaries."""
        path = Path(path)
        pages: list[ParsedPage] = []
        try:
            with pymupdf.open(path) as document:
                page_count = len(document)
                previous_headers: set[tuple[str, ...]] = set()
                for page_index, page in enumerate(document, start=1):
                    text = page.get_text("text") or ""
                    tables = self._extract_tables(page, path, page_index)
                    for table_index, table in enumerate(tables, start=1):
                        if table.headers in previous_headers:
                            tables[table_index - 1] = Table(
                                headers=table.headers,
                                rows=table.rows,
                                title=f"{table.title or f'Table {table_index}'} (continued)",
                                units=table.units,
                            )
                    previous_headers = {table.headers for table in tables}
                    pages.append(
                        ParsedPage(
                            content=text,
                            tables=tuple(tables),
                            page_number=page_index,
                            page_count=page_count,
                        )
                    )
        except Exception as exc:
            raise ValueError(f"Could not parse PDF {path}: {exc}") from exc
        return pages

    @staticmethod
    def _extract_tables(page: object, path: Path, page_number: int) -> list[Table]:
        """Use PyMuPDF's table detector; text extraction remains available on failure."""
        find_tables = getattr(page, "find_tables", None)
        if find_tables is None:
            logger.warning("Table detection unavailable on %s page %s", path, page_number)
            return []
        try:
            finder = find_tables(strategy="lines")
            extracted: list[Table] = []
            for index, detected in enumerate(getattr(finder, "tables", []), start=1):
                raw_rows = detected.extract() or []
                cleaned = [tuple(clean_cell(cell) for cell in row) for row in raw_rows]
                cleaned = [row for row in cleaned if any(cell for cell in row)]
                if not cleaned:
                    continue
                extracted.append(
                    Table(
                        headers=cleaned[0],
                        rows=tuple(cleaned[1:]),
                        title=f"Table {index}",
                    )
                )
            return extracted
        except Exception as exc:
            logger.warning(
                "Table extraction failed for %s page %s: %s", path, page_number, exc
            )
            return []