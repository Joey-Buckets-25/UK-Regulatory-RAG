"""Embedding generation and Qdrant vector store operations.

Uses sentence-transformers for local embedding generation and
Qdrant for vector storage and similarity search.
"""

from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
)

from app.config import settings
from app.chunker import Chunk


# Module-level singletons (initialized on first use)
_model: SentenceTransformer | None = None
_client: QdrantClient | None = None


def get_embedding_model() -> SentenceTransformer:
    """Lazy-load the embedding model."""
    global _model
    if _model is None:
        _model = SentenceTransformer(settings.EMBEDDING_MODEL)
    return _model


def get_qdrant_client() -> QdrantClient:
    """Lazy-load the Qdrant client."""
    global _client
    if _client is None:
        if settings.QDRANT_URL:
            _client = QdrantClient(
                url=settings.QDRANT_URL,
                api_key=settings.QDRANT_API_KEY,
            )
        else:
            _client = QdrantClient(
                host=settings.QDRANT_HOST,
                port=settings.QDRANT_PORT,
            )
    return _client


def ensure_collection():
    """Create the Qdrant collection if it doesn't exist."""
    client = get_qdrant_client()
    model = get_embedding_model()
    dim = model.get_sentence_embedding_dimension()
    
    collections = [c.name for c in client.get_collections().collections]
    if settings.QDRANT_COLLECTION not in collections:
        client.create_collection(
            collection_name=settings.QDRANT_COLLECTION,
            vectors_config=VectorParams(
                size=dim,
                distance=Distance.COSINE,
            ),
        )
        print(f"Created collection '{settings.QDRANT_COLLECTION}' with dim={dim}")
    else:
        print(f"Collection '{settings.QDRANT_COLLECTION}' already exists")


def embed_chunks(chunks: list[Chunk]) -> list[list[float]]:
    """Generate embeddings for a list of chunks."""
    model = get_embedding_model()
    texts = [c.text for c in chunks]
    embeddings = model.encode(texts, show_progress_bar=True, batch_size=32)
    return embeddings.tolist()


def upsert_chunks(chunks: list[Chunk], embeddings: list[list[float]]):
    """Store chunks with embeddings in Qdrant."""
    client = get_qdrant_client()
    
    points = [
        PointStruct(
            id=chunk.id,
            vector=embedding,
            payload={
                "text": chunk.text,
                "source": chunk.source,
                "section": chunk.section,
                "chunk_index": chunk.chunk_index,
                **chunk.metadata,
            },
        )
        for chunk, embedding in zip(chunks, embeddings)
    ]
    
    # Upsert in batches of 100
    batch_size = 100
    for i in range(0, len(points), batch_size):
        batch = points[i : i + batch_size]
        client.upsert(
            collection_name=settings.QDRANT_COLLECTION,
            points=batch,
        )
    
    print(f"Upserted {len(points)} chunks to Qdrant")


def search(
    query: str,
    top_k: int = 5,
    source_filter: str | None = None,
) -> list[dict]:
    """Semantic search over the regulatory document collection.
    
    Args:
        query: Natural language query
        top_k: Number of results to return
        source_filter: Optional filter by document source (e.g. "GDPR")
    
    Returns:
        List of result dicts with text, source, section, and score
    """
    model = get_embedding_model()
    client = get_qdrant_client()
    
    query_vector = model.encode(query).tolist()
    
    search_filter = None
    if source_filter:
        search_filter = Filter(
            must=[
                FieldCondition(
                    key="source",
                    match=MatchValue(value=source_filter),
                )
            ]
        )
    
    results = client.search(
        collection_name=settings.QDRANT_COLLECTION,
        query_vector=query_vector,
        limit=top_k,
        query_filter=search_filter,
    )
    
    return [
        {
            "text": hit.payload["text"],
            "source": hit.payload["source"],
            "section": hit.payload["section"],
            "chunk_index": hit.payload["chunk_index"],
            "score": hit.score,
        }
        for hit in results
    ]


def get_collection_stats() -> dict:
    """Get statistics about the current collection."""
    client = get_qdrant_client()
    try:
        info = client.get_collection(settings.QDRANT_COLLECTION)
        return {
            "total_vectors": info.vectors_count,
            "indexed_vectors": info.indexed_vectors_count,
            "status": info.status.value,
        }
    except Exception:
        return {"total_vectors": 0, "status": "not_found"}
