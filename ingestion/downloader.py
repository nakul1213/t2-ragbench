"""Download ConvFinQA data through Hugging Face's idempotent local cache."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from datasets import Dataset, DatasetDict, DownloadMode, load_dataset
from huggingface_hub import HfApi

logger = logging.getLogger(__name__)


class DatasetDownloader:
    """Load a dataset configuration and record the resolved Hub revision."""

    def __init__(
        self,
        dataset_id: str,
        configuration: str,
        cache_dir: Path,
        revision: str = "main",
    ) -> None:
        self.dataset_id = dataset_id
        self.configuration = configuration
        self.cache_dir = Path(cache_dir)
        self.requested_revision = revision
        self.resolved_revision = revision

    def download(self, split: str | None = None) -> dict[str, Dataset]:
        """Load one split or every configured split, reusing the HF cache.

        A named branch or tag is resolved to its immutable commit SHA before
        loading. Passing a commit SHA makes offline/repeated runs reproducible.
        """
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.resolved_revision = self._resolve_revision()
        logger.info(
            "Loading %s/%s at revision %s (split=%s)",
            self.dataset_id,
            self.configuration,
            self.resolved_revision,
            split or "all",
        )
        loaded: Dataset | DatasetDict = load_dataset(
            self.dataset_id,
            self.configuration,
            split=split,
            revision=self.resolved_revision,
            cache_dir=str(self.cache_dir),
            download_mode=DownloadMode.REUSE_DATASET_IF_EXISTS,
        )
        if isinstance(loaded, Dataset):
            return {split or "dataset": loaded}
        return dict(loaded.items())

    def _resolve_revision(self) -> str:
        """Resolve a movable ref to a commit SHA when Hub metadata is reachable."""
        if len(self.requested_revision) >= 40 and all(
            char in "0123456789abcdefABCDEF" for char in self.requested_revision
        ):
            self._write_snapshot(self.requested_revision)
            return self.requested_revision
        try:
            info = HfApi().dataset_info(
                repo_id=self.dataset_id, revision=self.requested_revision
            )
            if info.sha:
                self._write_snapshot(info.sha)
                return info.sha
        except Exception as exc:  # Hub may be unavailable while a cached SHA exists.
            logger.warning(
                "Could not resolve dataset revision %s: %s",
                self.requested_revision,
                exc,
            )
        self._write_snapshot(self.requested_revision)
        return self.requested_revision

    def _write_snapshot(self, resolved_sha: str) -> None:
        """Persist the exact Hub snapshot used for repeatable reruns."""
        snapshot_path = self.cache_dir / "dataset_snapshot.json"
        snapshot_path.write_text(
            json.dumps(
                {
                    "dataset_id": self.dataset_id,
                    "configuration": self.configuration,
                    "requested_revision": self.requested_revision,
                    "resolved_revision": resolved_sha,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        logger.info("Recorded dataset snapshot in %s", snapshot_path)


def rows_from_dataset(dataset: Dataset, limit: int | None = None) -> list[dict[str, Any]]:
    """Return dataset rows as ordinary dictionaries, optionally capped."""
    count = len(dataset) if limit is None else min(len(dataset), max(limit, 0))
    return [dataset[index] for index in range(count)]