from functools import lru_cache
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from .config import Settings
from .pipeline import build_retriever

app = FastAPI(title="Enterprise Financial RAG Retriever", version="0.1.0")


class RetrieveRequest(BaseModel):
    query: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=50)


@lru_cache(maxsize=1)
def get_retriever():
    return build_retriever(Settings())


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/retrieve")
def retrieve(request: RetrieveRequest):
    try:
        results = get_retriever().retrieve(request.query, top_k=request.top_k)
        return [result.to_dict() for result in results]
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
