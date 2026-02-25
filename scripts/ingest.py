"""Ingest regulatory documents into Qdrant.

Usage:
    python -m scripts.ingest

Processes all .txt files in the data/ directory, chunks them,
generates embeddings, and stores them in Qdrant.
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.config import settings
from app.chunker import process_document
from app.embeddings import ensure_collection, embed_chunks, upsert_chunks


# Map filenames to human-readable source names
SOURCE_MAP = {
    "gdpr.txt": "GDPR (UK)",
    "fca_handbook.txt": "FCA Handbook",
    "companies_act.txt": "Companies Act 2006",
}


def ingest_all():
    """Process and ingest all documents in the data/ directory."""
    data_dir = Path("data")
    
    if not data_dir.exists():
        print("Error: data/ directory not found")
        return
    
    # Ensure Qdrant collection exists
    ensure_collection()
    
    total_chunks = 0
    
    for filepath in sorted(data_dir.glob("*.txt")):
        source = SOURCE_MAP.get(filepath.name, filepath.stem)
        print(f"\n{'='*60}")
        print(f"Processing: {filepath.name} → {source}")
        print(f"{'='*60}")
        
        # Chunk the document
        chunks = process_document(
            filepath=str(filepath),
            source=source,
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
        )
        print(f"  Chunks created: {len(chunks)}")
        
        if not chunks:
            print("  Skipping — no chunks generated")
            continue
        
        # Generate embeddings
        print(f"  Generating embeddings...")
        embeddings = embed_chunks(chunks)
        
        # Store in Qdrant
        print(f"  Upserting to Qdrant...")
        upsert_chunks(chunks, embeddings)
        
        total_chunks += len(chunks)
        
        # Print sample
        print(f"  Sample chunk: {chunks[0].section} → {chunks[0].text[:100]}...")
    
    print(f"\n{'='*60}")
    print(f"Ingestion complete. Total chunks: {total_chunks}")
    print(f"{'='*60}")


if __name__ == "__main__":
    ingest_all()
