"""Command-line interface for running ConvFinQA ingestion."""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from ingestion.pipeline import IngestionConfig, IngestionPipeline


def build_parser() -> argparse.ArgumentParser:
    """Create the ingestion command-line parser."""
    parser = argparse.ArgumentParser(description="Ingest ConvFinQA from Hugging Face.")
    parser.add_argument("--config", type=Path, default=Path("configs/convfinqa.json"))
    parser.add_argument("--split", help="One split name; omit to ingest all splits.")
    parser.add_argument("--dataset-id")
    parser.add_argument("--configuration")
    parser.add_argument("--revision", help="Hub branch, tag, or commit SHA.")
    parser.add_argument("--raw-dir", type=Path)
    parser.add_argument("--processed-dir", type=Path)
    parser.add_argument("--max-records", type=int, help="Optional per-split limit for smoke tests.")
    parser.add_argument(
        "--skip-source-downloads",
        action="store_true",
        help="Download/map QA rows only; do not retrieve or parse original source files.",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=("DEBUG", "INFO", "WARNING", "ERROR"),
    )
    return parser


def main() -> None:
    """Run the pipeline and emit its report location."""
    args = build_parser().parse_args()
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    values = json.loads(args.config.read_text(encoding="utf-8")) if args.config.is_file() else {}
    config = IngestionConfig(
        dataset_id=args.dataset_id or values.get("dataset_id", "G4KMU/t2-ragbench"),
        configuration=args.configuration or values.get("configuration", "ConvFinQA"),
        revision=args.revision or values.get("revision", "main"),
        raw_dir=args.raw_dir or Path(values.get("raw_dir", "data/raw")),
        processed_dir=args.processed_dir or Path(values.get("processed_dir", "data/processed")),
        download_sources=not args.skip_source_downloads and values.get("download_sources", True),
        max_records=args.max_records,
    )
    report = IngestionPipeline(config).run(split=args.split)
    report_path = (
        config.processed_dir
        / config.configuration
        / (args.split or "all")
        / "report.json"
    )
    print(f"Ingested {report.records_downloaded} records; report: {report_path}")


if __name__ == "__main__":
    main()