"""Typed records shared by the dataset, parser, and mapping components."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any


def json_safe(value: Any) -> Any:
    """Convert common Python values into JSON-serializable equivalents."""
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, Path):
        return value.as_posix()
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


@dataclass(frozen=True)
class Table:
    """A table with explicit column headers and row relationships."""

    headers: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]
    title: str | None = None
    units: str | None = None


@dataclass(frozen=True)
class ParsedPage:
    """Format-independent page or section produced by a document parser."""

    content: str
    tables: tuple[Table, ...] = ()
    page_number: int | None = None
    page_count: int | None = None
    section: str | None = None


@dataclass(frozen=True)
class NormalizedDocument:
    """A normalized, traceable source document or document page."""

    document_id: str
    source_id: str
    source_name: str
    document_type: str
    page_number: int | None
    section: str | None
    content: str
    tables: tuple[Table, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable representation."""
        return json_safe(asdict(self))


@dataclass
class QARecord:
    """Benchmark question plus its original answer and source mapping."""

    record_id: str
    dataset_id: str
    configuration: str
    split: str
    question: str
    answer: str | None
    original_answer: str | None
    program_answer: str | None
    source_id: str | None
    source_document_id: str | None
    source_name: str | None
    gold_evidence: Any | None = None
    numerical_reasoning_program: Any | None = None
    benchmark_context: str | None = None
    benchmark_table: str | None = None
    pre_text: str | None = None
    post_text: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    mapping_status: str = "referenced"

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable representation."""
        return json_safe(asdict(self))


@dataclass
class IngestionReport:
    """Run totals and validation counters written with each pipeline run."""

    dataset_id: str
    configuration: str
    revision: str
    records_downloaded: int = 0
    documents_retrieved: int = 0
    documents_parsed_successfully: int = 0
    parsing_failures: int = 0
    missing_source_documents: int = 0
    tables_extracted: int = 0
    duplicate_documents: int = 0
    missing_table_headers: int = 0
    invalid_numerical_values: int = 0
    incorrect_document_mappings: int = 0
    empty_documents: int = 0
    mapping_status_counts: dict[str, int] = field(default_factory=dict)
    validation_errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable representation."""
        return json_safe(asdict(self))