"""Restartable ConvFinQA dataset-to-document ingestion orchestration."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Iterable

from ingestion.downloader import DatasetDownloader, rows_from_dataset
from ingestion.mapper import map_dataset_record
from ingestion.markdown_tables import parse_markdown_table
from ingestion.normalizer import normalize_page
from ingestion.parsers import parser_for
from ingestion.schemas import IngestionReport, NormalizedDocument, QARecord, json_safe
from ingestion.source_retriever import SourceRetrievalError, SourceRetriever
from ingestion.validation import validate_documents_and_mappings

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class IngestionConfig:
    """Paths and dataset settings for one reproducible ingestion run."""

    dataset_id: str = "G4KMU/t2-ragbench"
    configuration: str = "ConvFinQA"
    revision: str = "main"
    raw_dir: Path = Path("data/raw")
    processed_dir: Path = Path("data/processed")
    download_sources: bool = True
    max_records: int | None = None


class IngestionPipeline:
    """Download, map, retrieve, parse, normalize, validate, and persist data."""

    def __init__(self, config: IngestionConfig) -> None:
        self.config = config

    def run(self, split: str | None = None) -> IngestionReport:
        """Run all configured splits or one selected split idempotently."""
        raw_dir = Path(self.config.raw_dir)
        processed_dir = Path(self.config.processed_dir) / self.config.configuration
        downloader = DatasetDownloader(
            self.config.dataset_id,
            self.config.configuration,
            raw_dir / "hf-datasets",
            self.config.revision,
        )
        datasets = downloader.download(split=split)
        report = IngestionReport(
            dataset_id=self.config.dataset_id,
            configuration=self.config.configuration,
            revision=downloader.resolved_revision,
        )

        records: list[QARecord] = []
        for split_name, dataset in datasets.items():
            rows = rows_from_dataset(dataset, self.config.max_records)
            report.records_downloaded += len(rows)
            records.extend(
                map_dataset_record(
                    row,
                    self.config.dataset_id,
                    self.config.configuration,
                    split_name,
                )
                for row in rows
            )

        documents: list[NormalizedDocument] = []
        if self.config.download_sources:
            retriever = SourceRetriever(
                self.config.dataset_id,
                self.config.configuration,
                raw_dir / "hf-hub",
                downloader.resolved_revision,
            )
            documents = self._retrieve_and_parse(records, retriever, report)
        else:
            report.missing_source_documents = sum(
                record.mapping_status == "missing_reference" for record in records
            )
            logger.info("Source retrieval disabled; references are recorded only")

        validate_documents_and_mappings(documents, records, report)
        output_dir = processed_dir / (split or "all")
        self._write_artifacts(output_dir, documents, records, report)
        logger.info(
            "Ingestion complete: %s records, %s retrieved sources, %s parsed sources, "
            "%s failures, %s tables",
            report.records_downloaded,
            report.documents_retrieved,
            report.documents_parsed_successfully,
            report.parsing_failures,
            report.tables_extracted,
        )
        return report

    def _retrieve_and_parse(
        self,
        records: list[QARecord],
        retriever: SourceRetriever,
        report: IngestionReport,
    ) -> list[NormalizedDocument]:
        """Retrieve each unique source once and update every linked record."""
        records_by_source: dict[str, list[QARecord]] = {}
        source_name_by_id: dict[str, str] = {}
        metadata_by_id: dict[str, dict[str, Any]] = {}
        for record in records:
            if not record.source_id or not record.source_name:
                record.mapping_status = "missing_reference"
                continue
            records_by_source.setdefault(record.source_id, []).append(record)
            source_name_by_id.setdefault(record.source_id, record.source_name)
            metadata_by_id.setdefault(record.source_id, record.metadata)

        documents: list[NormalizedDocument] = []
        for source_id, linked_records in records_by_source.items():
            file_name = source_name_by_id[source_id]
            try:
                source_path = retriever.retrieve(file_name)
                report.documents_retrieved += 1
            except SourceRetrievalError as exc:
                report.missing_source_documents += 1
                for record in linked_records:
                    record.mapping_status = "source_missing"
                logger.warning("Source missing for %s: %s", source_id, exc)
                continue

            try:
                parsed_pages = parser_for(source_path).parse(source_path)
                if not parsed_pages:
                    raise ValueError("Parser returned no pages or sections")
                dataset_table = next(
                    (
                        table
                        for record in linked_records
                        if (table := parse_markdown_table(record.benchmark_table)) is not None
                    ),
                    None,
                )
                normalized = [
                    normalize_page(page, source_id, source_path, metadata_by_id[source_id])
                    for page in parsed_pages
                ]
                if dataset_table and not any(document.tables for document in normalized):
                    normalized = [
                        replace(
                            document,
                            tables=(dataset_table,),
                            metadata={**document.metadata, "table_source": "benchmark_markdown"},
                        )
                        for document in normalized
                    ]
                documents.extend(normalized)
                report.documents_parsed_successfully += 1
                report.tables_extracted += sum(len(document.tables) for document in normalized)
                for record in linked_records:
                    record.mapping_status = "parsed"
            except Exception as exc:
                report.parsing_failures += 1
                for record in linked_records:
                    record.mapping_status = "parse_failed"
                logger.exception("Parsing failed for source %s: %s", source_id, exc)
        return documents

    @staticmethod
    def _write_artifacts(
        output_dir: Path,
        documents: Iterable[NormalizedDocument],
        records: Iterable[QARecord],
        report: IngestionReport,
    ) -> None:
        """Atomically replace JSONL and report outputs to support reruns."""
        output_dir.mkdir(parents=True, exist_ok=True)
        IngestionPipeline._write_jsonl(
            output_dir / "documents.jsonl", (item.to_dict() for item in documents)
        )
        IngestionPipeline._write_jsonl(
            output_dir / "mappings.jsonl", (item.to_dict() for item in records)
        )
        report_path = output_dir / "report.json"
        temporary = report_path.with_suffix(".json.tmp")
        temporary.write_text(
            json.dumps(report.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8"
        )
        temporary.replace(report_path)

    @staticmethod
    def _write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
        """Write a JSONL file through a temporary path before replacement."""
        temporary = path.with_suffix(path.suffix + ".tmp")
        with temporary.open("w", encoding="utf-8", newline="\n") as stream:
            for row in rows:
                stream.write(json.dumps(json_safe(row), ensure_ascii=False) + "\n")
        temporary.replace(path)