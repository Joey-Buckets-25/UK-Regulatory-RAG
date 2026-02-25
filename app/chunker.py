"""Document chunking with metadata preservation.

Splits regulatory documents into overlapping chunks while preserving
section headers and document source metadata for citation generation.
"""

import re
import uuid
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Chunk:
    """A chunk of text with metadata for retrieval and citation."""
    id: str
    text: str
    source: str          # e.g. "GDPR", "FCA Handbook", "Companies Act 2006"
    section: str         # e.g. "Article 17 - Right to Erasure"
    chunk_index: int     # position within section
    metadata: dict = field(default_factory=dict)


def detect_sections(text: str, source: str) -> list[tuple[str, str]]:
    """Detect section boundaries in regulatory text.
    
    Returns list of (section_title, section_body) tuples.
    """
    # Patterns for common regulatory document structures
    patterns = {
        "GDPR": r"(?m)^(Article\s+\d+[a-z]?\s*[\-–—]\s*.+?)$",
        "FCA": r"(?m)^(\d+\.\d+[\.\d]*\s+.+?)$",
        "Companies Act": r"(?m)^((?:Section|Part|Chapter)\s+\d+[A-Z]?\s*[\-–—:]\s*.+?)$",
    }
    
    # Try source-specific pattern first, fallback to generic heading detection
    pattern = patterns.get(source)
    if not pattern:
        pattern = r"(?m)^((?:Article|Section|Part|Chapter|Rule|Regulation)\s+\d+[\w.]*\s*[\-–—:]\s*.+?)$"
    
    matches = list(re.finditer(pattern, text))
    
    if not matches:
        # No sections detected — treat entire text as one section
        return [(source, text)]
    
    sections = []
    for i, match in enumerate(matches):
        title = match.group(1).strip()
        start = match.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[start:end].strip()
        sections.append((title, body))
    
    return sections


def chunk_text(text: str, chunk_size: int = 512, overlap: int = 64) -> list[str]:
    """Split text into overlapping chunks by token-approximate word count.
    
    Uses word boundaries to avoid mid-word splits.
    Rough approximation: 1 token ≈ 0.75 words for English text.
    """
    words = text.split()
    # Convert token target to word target (tokens are ~1.33 words)
    word_target = int(chunk_size * 0.75)
    word_overlap = int(overlap * 0.75)
    
    if len(words) <= word_target:
        return [text] if text.strip() else []
    
    chunks = []
    start = 0
    while start < len(words):
        end = start + word_target
        chunk = " ".join(words[start:end])
        if chunk.strip():
            chunks.append(chunk)
        start = end - word_overlap
    
    return chunks


def process_document(filepath: str, source: str, chunk_size: int = 512, overlap: int = 64) -> list[Chunk]:
    """Process a regulatory document into retrieval-ready chunks.
    
    Args:
        filepath: Path to the .txt document
        source: Human-readable source name (e.g. "GDPR")
        chunk_size: Target chunk size in tokens
        overlap: Overlap between consecutive chunks in tokens
    
    Returns:
        List of Chunk objects ready for embedding and storage
    """
    text = Path(filepath).read_text(encoding="utf-8")
    
    # Clean up common formatting issues
    text = re.sub(r"\n{3,}", "\n\n", text)  # Collapse excessive newlines
    text = re.sub(r"[ \t]+", " ", text)      # Normalize whitespace
    
    sections = detect_sections(text, source)
    chunks = []
    
    for section_title, section_body in sections:
        text_chunks = chunk_text(section_body, chunk_size, overlap)
        
        for idx, chunk_text_content in enumerate(text_chunks):
            chunks.append(Chunk(
                id=str(uuid.uuid4()),
                text=chunk_text_content,
                source=source,
                section=section_title,
                chunk_index=idx,
                metadata={
                    "filepath": filepath,
                    "total_chunks_in_section": len(text_chunks),
                }
            ))
    
    return chunks
