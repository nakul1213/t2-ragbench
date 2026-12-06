"""Retrieve source files referenced by the T2-RAGBench dataset."""

from __future__ import annotations

import logging
from pathlib import Path, PurePosixPath

from huggingface_hub import hf_hub_download

logger = logging.getLogger(__name__)


class SourceRetrievalError(RuntimeError):
    """Raised when a referenced source file cannot be retrieved safely."""


def canonical_repository_path(configuration: str, file_name: str) -> str:
    """Convert a dataset-relative filename into a safe Hub repository path."""
    path = PurePosixPath(file_name.replace("\\", "/"))
    if path.is_absolute() or ".." in path.parts or (path.parts and ":" in path.parts[0]):
        raise SourceRetrievalError(f"Unsafe source path: {file_name!r}")
    if path.parts and path.parts[0] == "data":
        return path.as_posix()
    return PurePosixPath("data", configuration, *path.parts).as_posix()


class SourceRetriever:
    """Fetch individual source files without cloning the multi-gigabyte repo."""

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
        self.revision = revision

    def repository_path(self, file_name: str) -> str:
        """Convert a dataset-relative filename into a safe Hub repository path."""
        return canonical_repository_path(self.configuration, file_name)

    def retrieve(self, file_name: str) -> Path:
        """Download one source file into the Hugging Face Hub cache."""
        repo_path = self.repository_path(file_name)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        try:
            path = hf_hub_download(
                repo_id=self.dataset_id,
                repo_type="dataset",
                filename=repo_path,
                revision=self.revision,
                cache_dir=str(self.cache_dir),
            )
        except Exception as exc:
            raise SourceRetrievalError(
                f"Unable to retrieve {repo_path} from {self.dataset_id}@{self.revision}: {exc}"
            ) from exc
        result = Path(path)
        if not result.is_file() or result.stat().st_size == 0:
            raise SourceRetrievalError(f"Retrieved source is empty or missing: {repo_path}")
        logger.debug("Retrieved %s to %s", repo_path, result)
        return result