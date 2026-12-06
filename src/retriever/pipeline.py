from pathlib import Path
from .config import Settings
from .chunking import chunk_documents
from .index import HybridIndex
from .retriever import HybridRetriever
from .storage import read_jsonl


def build_retriever(settings: Settings, rebuild: bool = False) -> HybridRetriever:
    settings.validate()
    index_dir = Path(settings.index_dir)
    if (index_dir / "manifest.json").exists() and not rebuild:
        index = HybridIndex.load(index_dir, settings.embedding_model)
    else:
        documents = read_jsonl(settings.normalized_jsonl)
        chunks = chunk_documents(documents, settings.chunk_size, settings.chunk_overlap)
        index = HybridIndex(settings.embedding_model)
        index.build(chunks)
        index.save(index_dir)
    return HybridRetriever(index, settings.reranker_model, settings.use_reranker, settings.rrf_k)
