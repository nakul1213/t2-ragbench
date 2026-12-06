"""Map benchmark rows to original source references without inventing fields."""

from __future__ import annotations

from typing import Any

from ingestion.normalizer import make_source_id
from ingestion.schemas import QARecord
from ingestion.source_retriever import canonical_repository_path

_EVIDENCE_FIELDS = ("gold_evidence", "evidence", "evidence_text", "supporting_facts")
_PROGRAM_FIELDS = ("numerical_reasoning_program", "reasoning_program", "gold_program", "program")


def map_dataset_record(
    row: dict[str, Any], dataset_id: str, configuration: str, split: str
) -> QARecord:
    """Create a loss-minimizing QA mapping from one dataset row.

    T2-RAGBench's ConvFinQA release exposes an answer but not the original
    step-by-step reasoning program or a separate gold-evidence field. Those
    values remain ``None`` unless a future/source row actually provides them.
    """
    raw_file_name = _first_text(row, ("file_name", "source_file", "document_path"))
    source_id: str | None = None
    source_name: str | None = raw_file_name
    if raw_file_name:
        repository_path = canonical_repository_path(configuration, raw_file_name)
        source_id = make_source_id(dataset_id, repository_path)

    context_id = _first_text(row, ("context_id", "document_id"))
    raw_id = _first_text(row, ("id", "record_id", "question_id"))
    record_id = raw_id or context_id or f"{split}:row"
    answer = _first_text(row, ("program_answer", "answer", "original_answer"))
    original_answer = _first_text(row, ("original_answer",))
    program_answer = _first_text(row, ("program_answer",))
    question = _first_text(row, ("question", "query")) or ""
    evidence = _first_present(row, _EVIDENCE_FIELDS)
    reasoning_program = _first_present(row, _PROGRAM_FIELDS)

    reserved = {
        "id", "record_id", "question_id", "question", "query", "answer",
        "original_answer", "program_answer", "file_name", "source_file",
        "document_path", "context", "table", "pre_text", "post_text",
        *_EVIDENCE_FIELDS, *_PROGRAM_FIELDS,
    }
    metadata = {key: value for key, value in row.items() if key not in reserved}
    if context_id:
        metadata["context_id"] = context_id
    return QARecord(
        record_id=record_id,
        dataset_id=dataset_id,
        configuration=configuration,
        split=split,
        question=question,
        answer=answer,
        original_answer=original_answer,
        program_answer=program_answer,
        source_id=source_id,
        source_document_id=source_id,
        source_name=source_name,
        gold_evidence=evidence,
        numerical_reasoning_program=reasoning_program,
        benchmark_context=_first_text(row, ("context",)),
        benchmark_table=_first_text(row, ("table",)),
        pre_text=_first_text(row, ("pre_text",)),
        post_text=_first_text(row, ("post_text",)),
        metadata=metadata,
        mapping_status="referenced" if source_id else "missing_reference",
    )


def _first_text(row: dict[str, Any], keys: tuple[str, ...]) -> str | None:
    """Get the first non-empty value among aliases as text."""
    for key in keys:
        value = row.get(key)
        if value is not None and str(value).strip():
            return str(value)
    return None


def _first_present(row: dict[str, Any], keys: tuple[str, ...]) -> Any | None:
    """Get the first explicitly provided value, including structured evidence."""
    for key in keys:
        if key in row and row[key] is not None:
            return row[key]
    return None