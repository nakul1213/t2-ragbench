"""Excel workbook parser using openpyxl's read-only interface."""

from __future__ import annotations

from pathlib import Path

from ingestion.parsers.base import DocumentParser, clean_cell
from ingestion.schemas import ParsedPage, Table


class ExcelParser(DocumentParser):
    """Parse each worksheet as a separate structured section."""

    def parse(self, path: Path) -> list[ParsedPage]:
        """Read .xlsx/.xlsm sheets without loading workbook styles into memory."""
        path = Path(path)
        try:
            from openpyxl import load_workbook
        except ImportError as exc:
            raise RuntimeError(
                "Excel parsing requires openpyxl; install project requirements."
            ) from exc
        try:
            workbook = load_workbook(path, read_only=True, data_only=True)
            pages: list[ParsedPage] = []
            try:
                for worksheet in workbook.worksheets:
                    rows = [
                        tuple(clean_cell(value) for value in row)
                        for row in worksheet.iter_rows(values_only=True)
                    ]
                    rows = [row for row in rows if any(cell for cell in row)]
                    tables: tuple[Table, ...] = ()
                    if rows:
                        tables = (
                            Table(
                                headers=rows[0],
                                rows=tuple(rows[1:]),
                                title=worksheet.title,
                            ),
                        )
                    pages.append(
                        ParsedPage(
                            content=f"Excel worksheet: {worksheet.title}.",
                            tables=tables,
                            section=worksheet.title,
                        )
                    )
            finally:
                workbook.close()
            return pages
        except Exception as exc:
            if isinstance(exc, (ImportError, RuntimeError)):
                raise
            raise ValueError(f"Could not parse Excel workbook {path}: {exc}") from exc