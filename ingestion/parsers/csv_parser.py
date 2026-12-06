"""CSV parser that keeps column and row structure intact."""

from __future__ import annotations

import csv
from io import StringIO
from pathlib import Path

from ingestion.parsers.base import DocumentParser, clean_cell
from ingestion.schemas import ParsedPage, Table


class CsvParser(DocumentParser):
    """Parse one CSV file as one structured table."""

    def parse(self, path: Path) -> list[ParsedPage]:
        """Read a CSV file with UTF-8 BOM support and dialect detection."""
        path = Path(path)
        try:
            text = path.read_text(encoding="utf-8-sig")
            sample = text[:8192]
            try:
                dialect = csv.Sniffer().sniff(sample) if sample else csv.excel
            except csv.Error:
                dialect = csv.excel
            rows = [
                tuple(clean_cell(cell) for cell in row)
                for row in csv.reader(StringIO(text, newline=""), dialect)
            ]
        except (OSError, UnicodeError, csv.Error) as exc:
            raise ValueError(f"Could not parse CSV {path}: {exc}") from exc
        rows = [row for row in rows if any(cell for cell in row)]
        if rows:
            table = Table(headers=rows[0], rows=tuple(rows[1:]), title=path.stem)
            content = f"CSV table: {path.name} ({len(rows) - 1} data rows)."
            return [ParsedPage(content=content, tables=(table,), section=path.stem)]
        return [ParsedPage(content="", section=path.stem)]