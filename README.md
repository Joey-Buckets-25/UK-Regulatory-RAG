# UK Regulatory RAG

AI-powered question answering over UK regulatory documents with cited sources.

**[Live Demo →](https://uk-regulatory-rag-490847345494.europe-west2.run.app)**

![Python](https://img.shields.io/badge/Python-3.11-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-0.104-green) ![Qdrant](https://img.shields.io/badge/Qdrant-Cloud-red) ![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4o-purple) ![GCP](https://img.shields.io/badge/GCP-Cloud%20Run-orange)

## What It Does

Ask natural language questions about UK regulations and get accurate, cited answers grounded in the source documents. Every response includes exact source references so you can verify the answer.

**Documents indexed:**
- UK GDPR (all 99 articles)
- FCA Handbook (PRIN, SYSC, COBS)
- Companies Act 2006 (Parts 10, 13, 15)

**Example queries:**
- "What are a data subject's rights under GDPR?"
- "What are the FCA's principles for businesses?"
- "What duties do company directors have?"

## Architecture
```
Browser → FastAPI (Cloud Run) → Qdrant Cloud (vector search)
                               → OpenAI GPT-4o (answer generation)
```

**How it works:**
1. Documents are split into chunks using section-aware splitting that preserves regulatory structure (Articles, Sections, Parts)
2. Chunks are embedded using all-MiniLM-L6-v2 (384-dim, runs locally — no API cost for embeddings)
3. User query is embedded and matched against document chunks via cosine similarity in Qdrant
4. Top matching chunks are assembled into context and sent to GPT-4o with a system prompt that enforces source citation
5. Response is returned with relevance scores and source references

## Tech Stack

| Component | Technology | Why |
|-----------|-----------|-----|
| Vector DB | Qdrant Cloud | Payload filtering (filter by source before similarity search), persistent storage, production-grade |
| Embeddings | all-MiniLM-L6-v2 | Fast, local, zero API cost, 384-dim vectors — ideal for retrieval over known documents |
| LLM | OpenAI GPT-4o | Best-in-class instruction following for legal text synthesis without hallucination |
| Backend | FastAPI | Async, type-safe, auto-generated OpenAPI docs |
| Chunking | Custom section-aware | Detects regulatory boundaries (Articles, Sections, Parts) — every chunk knows where it came from |
| Frontend | Vanilla HTML/JS | Zero dependencies, instant load, dark-mode professional UI |
| Deployment | GCP Cloud Run | Serverless, scales to zero, ~$0-5/month |

## Key Design Decisions

**Section-aware chunking over naive splitting:** Regulatory documents have strict hierarchical structure. Naive chunking splits mid-paragraph and loses section context. The chunker detects boundaries using regex patterns specific to GDPR articles, FCA sections, and Companies Act parts — preserving metadata for accurate citation.

**Local embeddings over API embeddings:** all-MiniLM-L6-v2 runs locally with sub-second encoding and zero cost. For retrieval over a fixed document set, fast consistent retrieval matters more than marginal quality gains from larger models.

**Qdrant over Chroma:** Qdrant supports payload-based filtering — users can filter by source document (e.g. only GDPR) before similarity search. This is critical for multi-document RAG where you need precision over a specific corpus.

**GPT-4o at temperature 0.1:** Legal text requires precise comprehension. Low temperature minimises creative interpretation. System prompt enforces citation format and instructs the model to answer only from provided context.

## Project Structure
```
UK-Regulatory-RAG/
├── app/
│   ├── main.py          # FastAPI application + ingestion endpoint
│   ├── config.py         # Environment configuration (local + cloud)
│   ├── chunker.py        # Section-aware document splitting
│   ├── embeddings.py     # Qdrant operations + embedding generation
│   └── rag.py            # RAG pipeline (retrieval → generation)
├── templates/
│   └── index.html        # Chat UI (dark mode, source filtering)
├── scripts/
│   ├── ingest.py         # One-command document ingestion
│   ├── scrape_gdpr.py    # GDPR article scraper
│   ├── scrape_fca.py     # FCA Handbook scraper
│   └── scrape_companies_act.py  # Companies Act scraper
├── data/                 # Scraped regulatory documents
├── Dockerfile            # Production container (Cloud Run)
├── docker-compose.yml    # Local development stack
└── requirements.txt
```

## Run Locally
```bash
# Clone
git clone https://github.com/Joey-Buckets-25/UK-Regulatory-RAG.git
cd UK-Regulatory-RAG

# Set environment variables
cp .env.example .env
# Add your OPENAI_API_KEY to .env

# Start Qdrant + app
docker-compose up -d

# Ingest documents
python -m scripts.ingest

# Open http://localhost:8000
```

## Deploy to GCP

See [DEPLOY.md](DEPLOY.md) for full deployment guide. Summary:
```bash
# Build and push
gcloud builds submit --tag europe-west2-docker.pkg.dev/PROJECT/cloud-run-source-deploy/uk-regulatory-rag

# Deploy
gcloud run deploy uk-regulatory-rag \
  --image europe-west2-docker.pkg.dev/PROJECT/cloud-run-source-deploy/uk-regulatory-rag \
  --region europe-west2 --memory 4Gi --cpu 2 \
  --set-secrets="OPENAI_API_KEY=openai-api-key:latest,QDRANT_URL=qdrant-url:latest,QDRANT_API_KEY=qdrant-api-key:latest"

# Ingest (one-time)
curl -X POST https://YOUR-URL/api/ingest
```

## Stats

- **409 document chunks** indexed across 3 regulatory documents
- **708KB** of regulatory text processed
- **~$0-5/month** running cost (Cloud Run scales to zero)
- **Sub-second** retrieval with local embeddings

## Author

**Joe Robson** — AI Engineer & Educator
- [LinkedIn](https://linkedin.com/in/josephrobson)
- [GitHub](https://github.com/Joey-Buckets-25)
- [trygraft.co.uk](https://trygraft.co.uk)
