"""
Embedder
────────
Takes parsed PYQs → embeds them → stores in ChromaDB
Run once after adding new PYQ PDFs.
"""

import chromadb
from chromadb.utils import embedding_functions
from pathlib import Path
from ingestion.pyq_loader import load_all_pyqs
from config import CHROMA_DB_PATH

COLLECTION_NAME = "pyq_questions"


def get_chroma_collection():
    """Return (or create) the ChromaDB collection."""
    client = chromadb.PersistentClient(path=CHROMA_DB_PATH)

    # Using sentence-transformers locally (free, no API key needed)
    ef = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name="all-MiniLM-L6-v2"
    )

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=ef,
        metadata={"hnsw:space": "cosine"}
    )
    return collection


def ingest_pyqs():
    """Full ingestion: load PDFs → parse → embed → store."""
    print("[Embedder] Loading PYQs...")
    questions = load_all_pyqs()

    if not questions:
        print("[Embedder] No questions to embed. Add PDFs to data/pyqs/ first.")
        return

    collection = get_chroma_collection()
    existing = collection.count()
    print(f"[Embedder] Existing vectors in DB: {existing}")

    # Prepare data for ChromaDB
    ids       = []
    documents = []
    metadatas = []

    for i, q in enumerate(questions):
        ids.append(f"pyq_{i}")
        # Embed the full raw question text for best similarity matching
        documents.append(q["raw_text"])
        metadatas.append({
            "question": q["question"][:500],
            "answer":   q.get("answer", ""),
            "options":  str(q.get("options", {}))
        })

    # Upsert (safe to run multiple times)
    collection.upsert(
        ids=ids,
        documents=documents,
        metadatas=metadatas
    )

    print(f"[Embedder] Stored {len(ids)} questions in ChromaDB.")


def retrieve_similar_pyqs(query: str, n_results: int = 3) -> list[dict]:
    """
    Given a news headline/summary, retrieve the most similar PYQs.
    These are used as few-shot examples for quiz generation.
    """
    collection = get_chroma_collection()

    if collection.count() == 0:
        print("[Embedder] Vector store is empty. Run ingest_pyqs() first.")
        return []

    results = collection.query(
        query_texts=[query],
        n_results=min(n_results, collection.count())
    )

    similar = []
    for i, doc in enumerate(results["documents"][0]):
        similar.append({
            "raw_text": doc,
            "metadata": results["metadatas"][0][i]
        })

    return similar


if __name__ == "__main__":
    ingest_pyqs()
