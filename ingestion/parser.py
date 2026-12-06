"""Backward-compatible exports for the modular document parsers."""

from ingestion.parsers import CsvParser, ExcelParser, HtmlParser, PdfParser

__all__ = ["CsvParser", "ExcelParser", "HtmlParser", "PdfParser"]
