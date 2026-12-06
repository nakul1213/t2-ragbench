import json
import re
from pathlib import Path
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer
from rank_bm25 import BM25Okapi
from .schemas import Chunk
from .storage import read_chunks, write_chunks


def tokenize(text: str) -> list[str]:
    # Retain decimal points, commas, percentages and common financial number notation.
    return re.findall(r"[a-z0-9]+(?:[.,%'-][a-z0-9]+)*", text.lower())


class HybridIndex:
    def __init__(self, model_name: str):
        self.model_name = model_name
        self.encoder = SentenceTransformer(model_name)
        self.chunks: list[Chunk] = []
        self.faiss_index = None
        self.bm25 = None

    def build(self, chunks: list[Chunk]) -> None:
        if not chunks:
            raise ValueError("Cannot build an index with zero chunks")
        self.chunks = chunks
        embeddings = self.encoder.encode(
            [chunk.text for chunk in chunks], batch_size=64,
            show_progress_bar=True, convert_to_numpy=True,
            normalize_embeddings=True,
        ).astype("float32")
        self.faiss_index = faiss.IndexFlatIP(embeddings.shape[1])
        self.faiss_index.add(embeddings)
        self.bm25 = BM25Okapi([tokenize(chunk.text) for chunk in chunks])

    def save(self, directory: str | Path) -> None:
        if self.faiss_index is None or self.bm25 is None:
            raise RuntimeError("Build the index before saving")
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.faiss_index, str(directory / "dense.faiss"))
        write_chunks(directory / "chunks.jsonl", self.chunks)
        manifest = {
            "embedding_model": self.model_name,
            "chunk_count": len(self.chunks),
            "embedding_dimension": self.faiss_index.d,
            "index_type": "IndexFlatIP",
            "normalized_embeddings": True,
        }
        (directory / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, directory: str | Path, model_name: str | None = None) -> "HybridIndex":
        directory = Path(directory)
        manifest_path = directory / "manifest.json"
        if not manifest_path.exists():
            raise FileNotFoundError(f"Index manifest missing in {directory}")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        stored_model = manifest["embedding_model"]
        if model_name and model_name != stored_model:
            raise ValueError(f"Index model is {stored_model}, requested {model_name}; rebuild the index")
        obj = cls(stored_model)
        obj.chunks = read_chunks(directory / "chunks.jsonl")
        obj.faiss_index = faiss.read_index(str(directory / "dense.faiss"))
        if obj.faiss_index.ntotal != len(obj.chunks):
            raise ValueError("FAISS index and chunk metadata counts differ")
        obj.bm25 = BM25Okapi([tokenize(chunk.text) for chunk in obj.chunks])
        return obj

    def dense_search(self, query: str, k: int) -> list[tuple[int, float]]:
        if self.faiss_index is None:
            raise RuntimeError("Index is not built or loaded")
        vector = self.encoder.encode([query], convert_to_numpy=True, normalize_embeddings=True).astype("float32")
        scores, indices = self.faiss_index.search(vector, min(k, len(self.chunks)))
        return [(int(i), float(score)) for i, score in zip(indices[0], scores[0]) if i >= 0]

    def sparse_search(self, query: str, k: int) -> list[tuple[int, float]]:
        if self.bm25 is None:
            raise RuntimeError("Index is not built or loaded")
        scores = self.bm25.get_scores(tokenize(query))
        order = np.argsort(scores)[::-1][:min(k, len(scores))]
        return [(int(i), float(scores[i])) for i in order if scores[i] > 0]
