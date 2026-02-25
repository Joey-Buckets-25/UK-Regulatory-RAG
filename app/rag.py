"""RAG pipeline: retrieval-augmented generation with source citations.

Orchestrates the full RAG flow:
1. Embed the user query
2. Retrieve relevant chunks from Qdrant
3. Build a grounded prompt with retrieved context
4. Generate a cited response via OpenAI
"""

from openai import OpenAI

from app.config import settings
from app.embeddings import search


SYSTEM_PROMPT = """You are a UK regulatory compliance assistant. You answer questions about UK legislation and regulations using ONLY the provided context from official regulatory documents.

RULES:
1. Answer ONLY based on the provided context. If the context doesn't contain enough information, say so clearly.
2. Always cite your sources using [Source: Document Name - Section] format after each claim.
3. Quote relevant text directly when it supports your answer.
4. If the question is ambiguous, explain what you found and ask for clarification.
5. Be precise with legal language — do not paraphrase in ways that change meaning.
6. If multiple regulations apply, explain how they interact.
7. Structure longer answers with clear headings where helpful.

You have access to: GDPR (UK), FCA Handbook excerpts, and the Companies Act 2006."""


def build_context_block(results: list[dict]) -> str:
    """Format retrieved chunks into a context block for the LLM."""
    if not results:
        return "No relevant context found in the regulatory documents."
    
    blocks = []
    for i, r in enumerate(results, 1):
        blocks.append(
            f"[{i}] Source: {r['source']} — {r['section']}\n"
            f"Relevance Score: {r['score']:.3f}\n"
            f"Content:\n{r['text']}\n"
        )
    return "\n---\n".join(blocks)


def rag_query(
    query: str,
    top_k: int = 5,
    source_filter: str | None = None,
    chat_history: list[dict] | None = None,
) -> dict:
    """Execute a full RAG query with retrieval and generation.
    
    Args:
        query: User's natural language question
        top_k: Number of chunks to retrieve
        source_filter: Optional filter to specific document
        chat_history: Optional list of previous messages for context
    
    Returns:
        Dict with 'answer', 'sources', and 'retrieved_chunks'
    """
    # Step 1: Retrieve relevant chunks
    retrieved = search(query, top_k=top_k, source_filter=source_filter)
    
    # Step 2: Build context
    context = build_context_block(retrieved)
    
    # Step 3: Construct messages
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    
    # Add chat history if provided (last 6 messages max)
    if chat_history:
        messages.extend(chat_history[-6:])
    
    # Add the current query with retrieved context
    user_message = (
        f"Context from UK regulatory documents:\n\n{context}\n\n"
        f"---\n\n"
        f"Question: {query}"
    )
    messages.append({"role": "user", "content": user_message})
    
    # Step 4: Generate response
    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    
    response = client.chat.completions.create(
        model=settings.CHAT_MODEL,
        messages=messages,
        temperature=0.1,  # Low temperature for factual accuracy
        max_tokens=2048,
    )
    
    answer = response.choices[0].message.content
    
    # Step 5: Extract unique sources for citation display
    sources = []
    seen = set()
    for r in retrieved:
        key = f"{r['source']}|{r['section']}"
        if key not in seen:
            seen.add(key)
            sources.append({
                "source": r["source"],
                "section": r["section"],
                "score": r["score"],
            })
    
    return {
        "answer": answer,
        "sources": sources,
        "retrieved_chunks": retrieved,
        "model": settings.CHAT_MODEL,
        "chunks_retrieved": len(retrieved),
    }
