from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Chunk:
    chunk_id: str
    document_id: str
    text: str
    source_id: str | None = None
    source_name: str | None = None
    document_type: str | None = None
    page_number: int | str | None = None
    section: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "Chunk":
        return cls(**value)


@dataclass
class RetrievedChunk:
    chunk: Chunk
    dense_score: float | None = None
    sparse_score: float | None = None
    rrf_score: float | None = None
    rerank_score: float | None = None
    final_score: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            **self.chunk.to_dict(),
            "scores": {
                "dense": self.dense_score,
                "sparse": self.sparse_score,
                "rrf": self.rrf_score,
                "rerank": self.rerank_score,
                "final": self.final_score,
            },
        }
