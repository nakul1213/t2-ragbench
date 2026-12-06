import hashlib
import re
from typing import Any, Iterable
from .schemas import Chunk


def table_to_text(table: Any) -> str:
    """Render common table representations while retaining headers and row labels."""
    if table is None:
        return ""
    if isinstance(table, str):
        return table.strip()
    if isinstance(table, list):
        if not table:
            return ""
        if all(isinstance(row, dict) for row in table):
            headers = list(dict.fromkeys(key for row in table for key in row))
            lines = [" | ".join(map(str, headers))]
            lines.extend(" | ".join(str(row.get(h, "")) for h in headers) for row in table)
            return "\n".join(lines)
        return "\n".join(" | ".join(map(str, row)) if isinstance(row, (list, tuple)) else str(row) for row in table)
    if isinstance(table, dict):
        headers = table.get("headers") or table.get("columns") or []
        rows = table.get("rows") or table.get("data") or []
        parts = [str(table["title"])] if table.get("title") else []
        if headers:
            parts.append(" | ".join(map(str, headers)))
        for row in rows:
            if isinstance(row, dict):
                parts.append(" | ".join(f"{key}: {value}" for key, value in row.items()))
            elif isinstance(row, (list, tuple)):
                parts.append(" | ".join(map(str, row)))
            else:
                parts.append(str(row))
        if not headers and not rows:
            parts.append(str({k: v for k, v in table.items() if k != "metadata"}))
        return "\n".join(parts)
    return str(table)


def document_to_text(document: dict[str, Any]) -> str:
    parts: list[str] = []
    title = document.get("source_name") or document.get("title")
    if title:
        parts.append(f"Document: {title}")
    if document.get("section"):
        parts.append(f"Section: {document['section']}")
    content = document.get("content") or document.get("text") or ""
    if content:
        parts.append(str(content).strip())
    tables = document.get("tables") or []
    if isinstance(tables, (dict, str)):
        tables = [tables]
    for number, table in enumerate(tables, start=1):
        rendered = table_to_text(table)
        if rendered:
            parts.append(f"Financial table {number}:\n{rendered}")
    return "\n\n".join(part for part in parts if part).strip()


def split_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Paragraph-aware character splitter; long paragraphs are windowed with overlap."""
    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Require chunk_size > overlap >= 0")
    text = re.sub(r"\r\n?", "\n", text).strip()
    if not text:
        return []
    paragraphs = re.split(r"\n\s*\n", text)
    chunks: list[str] = []
    current = ""
    for paragraph in paragraphs:
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        if len(paragraph) > chunk_size:
            if current:
                chunks.append(current.strip())
                current = ""
            start = 0
            while start < len(paragraph):
                end = min(start + chunk_size, len(paragraph))
                chunks.append(paragraph[start:end])
                if end == len(paragraph):
                    break
                start = end - overlap
            continue
        candidate = f"{current}\n\n{paragraph}" if current else paragraph
        if len(candidate) <= chunk_size:
            current = candidate
        else:
            if current:
                chunks.append(current.strip())
            tail = current[-overlap:] if overlap else ""
            current = f"{tail}\n\n{paragraph}".strip() if tail else paragraph
            if len(current) > chunk_size:
                chunks.append(current[:chunk_size])
                current = current[chunk_size - overlap:] if overlap else ""
    if current.strip():
        chunks.append(current.strip())
    return chunks


def chunk_documents(documents: Iterable[dict[str, Any]], chunk_size: int = 900, overlap: int = 120) -> list[Chunk]:
    result: list[Chunk] = []
    for doc_number, document in enumerate(documents):
        document_id = str(document.get("document_id") or f"document-{doc_number}")
        for chunk_number, piece in enumerate(split_text(document_to_text(document), chunk_size, overlap)):
            raw_id = f"{document_id}:{chunk_number}:{piece[:80]}"
            chunk_id = hashlib.sha1(raw_id.encode("utf-8")).hexdigest()
            result.append(Chunk(
                chunk_id=chunk_id,
                document_id=document_id,
                text=piece,
                source_id=document.get("source_id"),
                source_name=document.get("source_name") or document.get("title"),
                document_type=document.get("document_type"),
                page_number=document.get("page_number"),
                section=document.get("section"),
                metadata=document.get("metadata") or {},
            ))
    return result
