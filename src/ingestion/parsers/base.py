"""Common parser interface and table-cell cleanup helpers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from ingestion.schemas import ParsedPage


class DocumentParser(ABC):
    """Interface for parsers returning format-independent pages/sections."""

    @abstractmethod
    def parse(self, path: Path) -> list[ParsedPage]:
        """Parse a document into one or more pages or named sections."""


def clean_cell(value: object) -> str:
    """Convert a parser cell into a compact, stable string value."""
    if value is None:
        return ""
    return " ".join(str(value).replace("\xa0", " ").split())


