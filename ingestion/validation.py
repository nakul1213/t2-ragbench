"""Validation checks for normalized documents and benchmark mappings."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
import hashlib
import json
from typing import Iterable

from ingestion.schemas import IngestionReport, NormalizedDocument, QARecord

_NUMERIC_LIKE = re.compile(r"^[\s$€£¥+\-−(]*[0-9][0-9,\.\s%$€£¥+\-−)]*$")
_NUMBER = re.compile(r"^[+-]?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?$")
_UNIT_SUFFIX = re.compile(r"\s+(?:thousand|million|billion|mn|bn)$", re.IGNORECASE)
_DUPLICATE_PARENTHETICAL = re.compile(r"^(?P<value>[^()]+?)\s*\(\s*[^()]+\s*\)$")


def parse_numeric_value(value: str) -> Decimal | None:
    """Parse common financial numbers, returning None for non-numeric text.

    Parentheses are treated as negatives; currency symbols, grouping commas,
    whitespace, percentages, and common magnitude words are accepted.
    """
    text = value.strip().replace("−", "-")
    if not text or not any(character.isdigit() for character in text):
        return None
    duplicate = _DUPLICATE_PARENTHETICAL.fullmatch(text)
    if duplicate:
        text = duplicate.group("value").strip()
    unitless = _UNIT_SUFFIX.sub("", text)
    if not _NUMERIC_LIKE.fullmatch(unitless):
        if unitless[:1] not in "$€£¥+-(" and not unitless[:1].isdigit():
            return None
        raise ValueError(f"Malformed numeric value: {value!r}")
    negative = unitless.startswith("(") and unitless.endswith(")")
    cleaned = unitless.strip("() ")
    cleaned = re.sub(r"[$€£¥%\s]", "", cleaned)
    if not _NUMBER.fullmatch(cleaned):
        raise ValueError(f"Malformed numeric value: {value!r}")
    try:
        number = Decimal(cleaned.replace(",", ""))
    except InvalidOperation as exc:
        raise ValueError(f"Malformed numeric value: {value!r}") from exc
    return -number if negative else number


def validate_documents_and_mappings(
    documents: Iterable[NormalizedDocument],
    records: Iterable[QARecord],
    report: IngestionReport,
) -> IngestionReport:
    """Update report validation counters; never mutates document/record data."""
    document_list = list(documents)
    record_list = list(records)
    seen_document_ids: set[str] = set()
    seen_content_hashes: set[str] = set()
    report.duplicate_documents = 0
    for document in document_list:
        content_key = json.dumps(
            {
                "type": document.document_type,
                "content": document.content,
                "tables": [
                    {"headers": table.headers, "rows": table.rows}
                    for table in document.tables
                ],
            },
            sort_keys=True,
            ensure_ascii=False,
        )
        content_hash = hashlib.sha256(content_key.encode("utf-8")).hexdigest()
        if document.document_id in seen_document_ids or content_hash in seen_content_hashes:
            report.duplicate_documents += 1
            _add_error(report, f"Duplicate parsed document: {document.document_id}")
        seen_document_ids.add(document.document_id)
        seen_content_hashes.add(content_hash)
    known_source_ids = {document.source_id for document in document_list}

    for document in document_list:
        if not document.content.strip() and not document.tables:
            report.empty_documents += 1
            _add_error(report, f"Empty parsed document: {document.document_id}")
        for table_index, table in enumerate(document.tables, start=1):
            if not table.headers or not any(header.strip() for header in table.headers):
                report.missing_table_headers += 1
                _add_error(
                    report,
                    f"Missing headers in {document.document_id}, table {table_index}",
                )
            for row_index, row in enumerate(table.rows, start=1):
                for cell in row:
                    value = cell.strip()
                    if not value or not any(char.isdigit() for char in value):
                        continue
                    try:
                        parse_numeric_value(value)
                    except ValueError:
                        report.invalid_numerical_values += 1
                        _add_error(
                            report,
                            f"Invalid numeric value {value!r} in {document.document_id} "
                            f"table {table_index}, row {row_index}",
                        )

    for record in record_list:
        if record.mapping_status == "parsed" and record.source_id not in known_source_ids:
            report.incorrect_document_mappings += 1
            _add_error(report, f"Mapping target not parsed for record {record.record_id}")
    report.mapping_status_counts = {}
    for record in record_list:
        report.mapping_status_counts[record.mapping_status] = (
            report.mapping_status_counts.get(record.mapping_status, 0) + 1
        )
    return report


def _add_error(report: IngestionReport, message: str) -> None:
    """Keep a bounded set of detailed examples while counters remain complete."""
    if len(report.validation_errors) < 100:
        report.validation_errors.append(message)