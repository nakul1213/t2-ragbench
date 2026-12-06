"""Format-specific financial document parsers."""

from pathlib import Path

from ingestion.parsers.base import DocumentParser
from ingestion.parsers.csv_parser import CsvParser
from ingestion.parsers.excel_parser import ExcelParser
from ingestion.parsers.html_parser import HtmlParser
from ingestion.parsers.pdf_parser import PdfParser

_PARSERS: dict[str, type[DocumentParser]] = {
    ".pdf": PdfParser,
    ".html": HtmlParser,
    ".htm": HtmlParser,
    ".csv": CsvParser,
    ".xlsx": ExcelParser,
    ".xlsm": ExcelParser,
}


def parser_for(path: Path) -> DocumentParser:
    """Return a parser for a supported file extension."""
    extension = path.suffix.lower()
    try:
        return _PARSERS[extension]()
    except KeyError as exc:
        supported = ", ".join(sorted(_PARSERS))
        raise ValueError(
            f"Unsupported document type {extension or '<none>'}; supported: {supported}"
        ) from exc


__all__ = ["CsvParser", "DocumentParser", "ExcelParser", "HtmlParser", "PdfParser", "parser_for"]