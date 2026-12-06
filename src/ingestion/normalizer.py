"""Normalize parsed pages into the stable retrieval-ready schema."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from ingestion.schemas import NormalizedDocument, ParsedPage


def make_source_id(dataset_id: str, repository_path: str) -> str:
    """Create a stable source identifier from the Hub repo path."""
    normalized_path = repository_path.replace("\\", "/")
    return f"{dataset_id}:{normalized_path}"


def normalize_page(
    parsed: ParsedPage,
    source_id: str,
    source_path: Path,
    metadata: dict[str, Any] | None = None,
) -> NormalizedDocument:
    """Build a deterministic normalized document from one parsed page."""
    source_metadata = dict(metadata or {})
    source_page = _to_int(source_metadata.get("page_number"))
    page_number = parsed.page_number
    if parsed.page_count == 1 and source_page is not None:
        page_number = source_page

    stable_key = f"{source_id}|{parsed.page_number}|{parsed.section or ''}"
    digest = hashlib.sha256(stable_key.encode("utf-8")).hexdigest()[:16]
    document_id = f"doc_{digest}"
    source_metadata["physical_page_number"] = parsed.page_number
    source_metadata["physical_page_count"] = parsed.page_count
    return NormalizedDocument(
        document_id=document_id,
        source_id=source_id,
        source_name=source_path.name,
        document_type=source_path.suffix.lower().lstrip(".") or "unknown",
        page_number=page_number,
        section=parsed.section,
        content=parsed.content.strip(),
        tables=parsed.tables,
        metadata=source_metadata,
    )


def _to_int(value: Any) -> int | None:
    """Convert a metadata value to int without raising on absent values."""
    try:
        return int(str(value).strip()) if value is not None else None
    except (TypeError, ValueError):
        return None