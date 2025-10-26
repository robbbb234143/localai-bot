"""Embedding and upsert utilities (Chroma + sentence-transformers).

Uses sentence-transformers locally for embeddings by default.
"""
import os
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer


def _get_model():
    # small, fast model for PoC
    return SentenceTransformer("all-MiniLM-L6-v2")


def embed_and_store(chunks, persist_directory="db/chroma"):
    model = _get_model()
    client = chromadb.Client(Settings(chroma_db_impl="duckdb+parquet", persist_directory=persist_directory))
    collection = client.get_or_create_collection("client_docs")

    docs = [c["text"] for c in chunks]
    ids = [c["id"] for c in chunks]
    metadatas = [{"source": c.get("source")} for c in chunks]

    # compute embeddings in batches
    batch_size = 64
    for i in range(0, len(docs), batch_size):
        batch_docs = docs[i:i+batch_size]
        batch_ids = ids[i:i+batch_size]
        batch_meta = metadatas[i:i+batch_size]
        embs = model.encode(batch_docs)
        collection.add(documents=batch_docs, metadatas=batch_meta, ids=batch_ids, embeddings=embs.tolist())

    client.persist()
