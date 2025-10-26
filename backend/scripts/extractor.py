"""Text chunking utilities.

Expose pages_to_chunks(pages, max_tokens, overlap)
Each chunk is a dict: {"id": id, "source": url, "text": chunk_text}
"""
import hashlib
import json
try:
    import tiktoken
    _TOK = tiktoken.get_encoding("cl100k_base")
except Exception:
    _TOK = None


def _token_count(text):
    if _TOK:
        return len(_TOK.encode(text))
    # fallback: approx tokens by words
    return len(text.split())


def _chunk_by_tokens(text, max_tokens=600, overlap=120):
    if _TOK:
        toks = _TOK.encode(text)
        chunks = []
        i = 0
        while i < len(toks):
            slice_toks = toks[i:i+max_tokens]
            chunks.append(_TOK.decode(slice_toks))
            i += max_tokens - overlap
        return chunks
    # fallback simple splitter by words
    words = text.split()
    chunks = []
    i = 0
    while i < len(words):
        chunk_words = words[i:i+max_tokens]
        chunks.append(" ".join(chunk_words))
        i += max_tokens - overlap
    return chunks


def pages_to_chunks(pages, max_tokens=600, overlap=120):
    out = []
    for page in pages:
        url = page.get("url")
        text = page.get("text","")
        if not text or not text.strip():
            continue
        chunks = _chunk_by_tokens(text, max_tokens=max_tokens, overlap=overlap)
        for c in chunks:
            h = hashlib.sha1((url + c[:200]).encode("utf-8",errors="ignore")).hexdigest()
            out.append({"id": h, "source": url, "text": c})
    return out
