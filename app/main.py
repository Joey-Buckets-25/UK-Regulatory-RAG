"""FastAPI application for UK Regulatory RAG.

Endpoints:
  GET  /           — Chat UI
  POST /api/chat   — RAG query endpoint
  GET  /api/stats  — Collection statistics
  GET  /api/health — Health check
"""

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

# Mount static files and templates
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
    """Serve the chat interface."""
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    """Process a RAG query and return a cited answer."""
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
    """Return collection statistics."""
    return get_collection_stats()


@app.get("/api/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy", "service": "uk-regulatory-rag"}
