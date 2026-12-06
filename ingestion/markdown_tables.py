"""Helpers for converting benchmark-provided Markdown tables to schema rows."""

from __future__ import annotations

import re

from ingestion.parsers.base import clean_cell
from ingestion.schemas import Table

_SEPARATOR_CELL = re.compile(r"^:?-{3,}:?$")


def parse_markdown_table(value: str | None) -> Table | None:
    """Convert a Markdown pipe table into explicit headers and rows.

    Returns ``None`` for text without a valid header and at least one data row.
    Escaped pipe handling is intentionally limited to the common ``\\|`` form.
    """
    if not value:
        return None
    rows: list[tuple[str, ...]] = []
    for line in value.splitlines():
        stripped = line.strip()
        if "|" not in stripped:
            continue
        cells = re.split(r"(?<!\\)\|", stripped.strip("|"))
        cleaned = tuple(clean_cell(cell.replace("\\|", "|")) for cell in cells)
        if cleaned and all(_SEPARATOR_CELL.fullmatch(cell.replace(" ", "")) for cell in cleaned):
            continue
        if any(cleaned):
            rows.append(cleaned)
    if len(rows) < 2:
        return None
    width = max(len(row) for row in rows)
    padded = [row + ("",) * (width - len(row)) for row in rows]
    return Table(headers=padded[0], rows=tuple(padded[1:]), title="Benchmark table")