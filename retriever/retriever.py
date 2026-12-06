from collections import defaultdict
from sentence_transformers import CrossEncoder
from .index import HybridIndex
from .schemas import RetrievedChunk


def reciprocal_rank_fusion(ranked_lists: list[list[tuple[int, float]]], rrf_k: int = 60) -> dict[int, float]:
    fused: dict[int, float] = defaultdict(float)
    for ranked in ranked_lists:
        for rank, (chunk_index, _) in enumerate(ranked, start=1):
            fused[chunk_index] += 1.0 / (rrf_k + rank)
    return dict(fused)


class HybridRetriever:
    def __init__(self, index: HybridIndex, reranker_model: str | None = None, use_reranker: bool = True, rrf_k: int = 60):
        self.index = index
        self.rrf_k = rrf_k
        self.reranker = CrossEncoder(reranker_model) if use_reranker and reranker_model else None

    def retrieve(self, query: str, top_k: int = 5, dense_candidates: int = 30, sparse_candidates: int = 30, rerank_candidates: int = 30) -> list[RetrievedChunk]:
        if not query or not query.strip():
            raise ValueError("query must not be empty")
        if top_k <= 0:
            raise ValueError("top_k must be positive")
        dense = self.index.dense_search(query, dense_candidates)
        sparse = self.index.sparse_search(query, sparse_candidates)
        dense_scores, sparse_scores = dict(dense), dict(sparse)
        fused = reciprocal_rank_fusion([dense, sparse], self.rrf_k)
        candidate_ids = sorted(fused, key=fused.get, reverse=True)[:rerank_candidates]
        if not candidate_ids:
            return []
        if self.reranker:
            pairs = [(query, self.index.chunks[i].text) for i in candidate_ids]
            scores = self.reranker.predict(pairs)
            ranked = sorted(zip(candidate_ids, scores), key=lambda item: float(item[1]), reverse=True)[:top_k]
            return [RetrievedChunk(
                chunk=self.index.chunks[i], dense_score=dense_scores.get(i),
                sparse_score=sparse_scores.get(i), rrf_score=fused[i],
                rerank_score=float(score), final_score=float(score),
            ) for i, score in ranked]
        return [RetrievedChunk(
            chunk=self.index.chunks[i], dense_score=dense_scores.get(i),
            sparse_score=sparse_scores.get(i), rrf_score=fused[i], final_score=fused[i],
        ) for i in candidate_ids[:top_k]]
