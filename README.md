# 🏛️ UK Regulatory RAG

**AI-powered compliance search across UK regulatory documents — with cited sources.**

Ask natural language questions about GDPR (UK), the FCA Handbook, and the Companies Act 2006. Every answer is grounded in the source documents with full citations and relevance scores.

![Python](https://img.shields.io/badge/Python-3.11-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green)
![Qdrant](https://img.shields.io/badge/Qdrant-Vector_DB-red)
![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4o-purple)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## What It Does

Enterprise compliance teams spend hours searching through legislation to answer regulatory questions. This system turns that into a 5-second natural language query with cited, verifiable answers.

**Try asking:**
- *"What rights does GDPR give individuals regarding their personal data?"*
- *"What are a company director's duties under the Companies Act?"*  
- *"How do GDPR data protection requirements interact with FCA regulations for financial firms?"*

Every response includes the exact source, section, and relevance score — so you can verify the answer against the original legislation.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Browser (Chat UI)                        │
└──────────────────────────┬──────────────────────────────────────┘
                           │ HTTP POST /api/chat
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                     FastAPI Application                          │
│                                                                  │
│  ┌──────────┐    ┌────────────────┐    ┌─────────────────────┐  │
│  │  Query    │───▶│ Embedding      │───▶│   Qdrant Vector DB  │  │
│  │  Input    │    │ (MiniLM-L6-v2) │    │   Semantic Search   │  │
│  └──────────┘    └────────────────┘    └────────┬────────────┘  │
│                                                  │               │
│                                         Top-K chunks             │
│                                         + metadata               │
│                                                  │               │
│  ┌──────────────────────────────────────────────▼────────────┐  │
│  │                   RAG Pipeline                             │  │
│  │  Context Assembly → Prompt Construction → Citation Parse   │  │
│  └──────────────────────────┬────────────────────────────────┘  │
│                              │                                   │
│                              ▼                                   │
│                    ┌──────────────────┐                          │
│                    │   OpenAI GPT-4o  │                          │
│                    │   (Generation)   │                          │
│                    └────────┬─────────┘                          │
│                              │                                   │
│                    Cited answer + sources                        │
└──────────────────────────────┬──────────────────────────────────┘
                               │
                               ▼
                     ┌──────────────────┐
                     │  Response with   │
                     │  source citations│
                     │  & relevance %   │
                     └──────────────────┘
```

### Data Pipeline

```
  Regulatory Documents (.txt)
          │
          ▼
  ┌───────────────┐
  │ Section Parser │──── Regex patterns per document type
  └───────┬───────┘     (Articles, Sections, Parts)
          │
          ▼
  ┌───────────────┐
  │   Chunker     │──── 512-token chunks with 64-token overlap
  └───────┬───────┘     Preserves section metadata
          │
          ▼
  ┌───────────────┐
  │  Embeddings   │──── all-MiniLM-L6-v2 (local, 384-dim)
  └───────┬───────┘
          │
          ▼
  ┌───────────────┐
  │    Qdrant     │──── Cosine similarity, payload filtering
  └───────────────┘     Source-level filtering (GDPR / FCA / Companies Act)
```

---

## Tech Stack

| Component | Technology | Why |
|-----------|-----------|-----|
| **Vector DB** | Qdrant | Production-grade, payload filtering, runs in Docker |
| **Embeddings** | all-MiniLM-L6-v2 | Fast, local, no API cost — 384-dim vectors |
| **LLM** | OpenAI GPT-4o | Best-in-class reasoning for legal text |
| **Backend** | FastAPI | Async, type-safe, auto-generated OpenAPI docs |
| **Chunking** | Custom | Section-aware splitting with metadata preservation |
| **Frontend** | Vanilla HTML/JS | Zero dependencies, instant load, responsive |

---

## Regulatory Documents

| Document | Scope | Use Case |
|----------|-------|----------|
| **GDPR (UK)** | Data protection, privacy rights, processing rules | Personal data handling, consent, breach notification |
| **FCA Handbook** | Financial conduct, advisory rules, compliance | Financial services regulation, conduct rules |
| **Companies Act 2006** | Corporate governance, director duties, reporting | Company formation, shareholder rights, fiduciary duties |

---

## Getting Started

### Prerequisites
- Python 3.11+
- Docker (for Qdrant)
- OpenAI API key

### 1. Clone and configure

```bash
git clone https://github.com/Joey-Buckets-25/uk-regulatory-rag.git
cd uk-regulatory-rag

cp .env.example .env
# Add your OpenAI API key to .env
```

### 2. Start Qdrant

```bash
docker run -d -p 6333:6333 -p 6334:6334 qdrant/qdrant
```

### 3. Install dependencies

```bash
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
```

### 4. Add regulatory documents

Place your regulatory `.txt` files in the `data/` directory:
- `data/gdpr.txt`
- `data/fca_handbook.txt`
- `data/companies_act.txt`

### 5. Ingest documents

```bash
python -m scripts.ingest
```

This will chunk the documents, generate embeddings locally, and store everything in Qdrant.

### 6. Run the application

```bash
uvicorn app.main:app --reload
```

Open [http://localhost:8000](http://localhost:8000) in your browser.

### Docker Compose (alternative)

```bash
docker compose up --build
```

This starts both Qdrant and the application in containers.

---

## API Reference

### `POST /api/chat`

```json
{
  "query": "What are the GDPR rights of data subjects?",
  "source_filter": "GDPR (UK)",
  "top_k": 5,
  "chat_history": []
}
```

**Response:**
```json
{
  "answer": "Under GDPR, data subjects have several key rights...",
  "sources": [
    {
      "source": "GDPR (UK)",
      "section": "Article 17 - Right to Erasure",
      "score": 0.892
    }
  ],
  "model": "gpt-4o",
  "chunks_retrieved": 5
}
```

### `GET /api/stats`

Returns collection statistics (vector count, index status).

### `GET /api/health`

Health check endpoint.

---

## Design Decisions

**Why Qdrant over Chroma?**  
Qdrant supports payload-based filtering (filter by source document before similarity search), which is critical for multi-document RAG. It also runs as a proper service with persistence, not just in-memory.

**Why local embeddings?**  
`all-MiniLM-L6-v2` runs locally with zero API cost and sub-second encoding. For a retrieval application over known documents, you don't need the latest OpenAI embedding model — fast, consistent retrieval matters more.

**Why section-aware chunking?**  
Naive chunking splits mid-paragraph and loses section context. This system detects regulatory section boundaries (Articles, Sections, Parts) and preserves them as metadata, so every retrieved chunk knows exactly where it came from.

**Why GPT-4o for generation?**  
Legal text requires precise comprehension and careful reasoning. GPT-4o's context handling and instruction following make it the right choice for synthesizing answers from regulatory language without hallucination.

---

## Project Structure

```
uk-regulatory-rag/
├── app/
│   ├── __init__.py
│   ├── config.py          # Environment configuration
│   ├── chunker.py         # Document chunking with section detection
│   ├── embeddings.py      # Embedding generation + Qdrant operations
│   ├── rag.py             # RAG pipeline (retrieval + generation)
│   └── main.py            # FastAPI application
├── scripts/
│   └── ingest.py          # Document ingestion pipeline
├── data/                  # Regulatory documents (.txt)
├── templates/
│   └── index.html         # Chat interface
├── static/                # Static assets
├── docker-compose.yml     # Full stack deployment
├── Dockerfile
├── requirements.txt
├── .env.example
└── README.md
```

---

## License

MIT

---

**Built by [Joe Robson](https://www.linkedin.com/in/joerobson/)** — AI Engineer building autonomous systems, RAG pipelines, and ML-powered tools.
