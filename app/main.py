"""FastAPI application for UK Regulatory RAG."""

import os
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from app.rag import rag_query
from app.embeddings import get_collection_stats

app = FastAPI(
    title="UK Regulatory RAG",
    description="AI-powered search over UK regulatory documents with cited sources",
    version="1.0.0",
)

# Mount static files only if directory exists
if os.path.isdir("static"):
    app.mount("/static", StaticFiles(directory="static"), name="static")

templates = Jinja2Templates(directory="templates")


class ChatRequest(BaseModel):
    query: str
    source_filter: str | None = None
    top_k: int = 5
    chat_history: list[dict] | None = None


class ChatResponse(BaseModel):
    answer: str
    sources: list[dict]
    model: str
    chunks_retrieved: int


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    result = rag_query(
        query=req.query,
        top_k=req.top_k,
        source_filter=req.source_filter,
        chat_history=req.chat_history,
    )
    return ChatResponse(
        answer=result["answer"],
        sources=result["sources"],
        model=result["model"],
        chunks_retrieved=result["chunks_retrieved"],
    )


@app.get("/api/stats")
async def stats():
    return get_collection_stats()


@app.get("/api/health")
async def health():
    return {"status": "healthy", "service": "uk-regulatory-rag"}


@app.post("/api/ingest")
async def ingest():
    """One-time ingestion endpoint. Run once after deployment."""
    from app.chunker import process_document
    from app.embeddings import ensure_collection, embed_chunks, upsert_chunks
    from app.config import settings

    SOURCE_MAP = {
        "gdpr.txt": "GDPR (UK)",
        "fca_handbook.txt": "FCA Handbook",
        "companies_act.txt": "Companies Act 2006",
    }

    data_dir = Path("data")
    if not data_dir.exists():
        return {"error": "data/ directory not found"}

    ensure_collection()
    total = 0
    results = []

    for filepath in sorted(data_dir.glob("*.txt")):
        source = SOURCE_MAP.get(filepath.name, filepath.stem)
        chunks = process_document(str(filepath), source, settings.CHUNK_SIZE, settings.CHUNK_OVERLAP)
        if chunks:
            embeddings = embed_chunks(chunks)
            upsert_chunks(chunks, embeddings)
            total += len(chunks)
            results.append({"source": source, "chunks": len(chunks)})

    return {"status": "complete", "total_chunks": total, "documents": results}
