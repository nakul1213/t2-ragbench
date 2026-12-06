from dataclasses import dataclass
import os


@dataclass(frozen=True)
class Settings:
    normalized_jsonl: str = os.getenv("NORMALIZED_JSONL", "data/processed/documents.jsonl")
    index_dir: str = os.getenv("RETRIEVER_INDEX_DIR", "artifacts/retriever")
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    reranker_model: str = os.getenv("RERANKER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")
    chunk_size: int = int(os.getenv("CHUNK_SIZE", "900"))
    chunk_overlap: int = int(os.getenv("CHUNK_OVERLAP", "120"))
    dense_candidates: int = int(os.getenv("DENSE_CANDIDATES", "30"))
    sparse_candidates: int = int(os.getenv("SPARSE_CANDIDATES", "30"))
    rerank_candidates: int = int(os.getenv("RERANK_CANDIDATES", "30"))
    rrf_k: int = int(os.getenv("RRF_K", "60"))
    use_reranker: bool = os.getenv("USE_RERANKER", "true").lower() == "true"

    def validate(self) -> None:
        if self.chunk_size <= 0:
            raise ValueError("chunk_size must be positive")
        if not 0 <= self.chunk_overlap < self.chunk_size:
            raise ValueError("chunk_overlap must be >= 0 and < chunk_size")
        if min(self.dense_candidates, self.sparse_candidates, self.rerank_candidates) <= 0:
            raise ValueError("Candidate counts must be positive")
