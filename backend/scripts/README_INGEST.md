Ingestion pipeline (crawler -> extractor -> embedder)

Quickstart
---------
1. Create and activate a venv and install requirements (recommended from `backend/`):

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install trafilatura sentence-transformers chromadb tiktoken pymupdf
```

2. Run the orchestrator (replace URL with the site you have permission to crawl):

```bash
python scripts/ingest.py --url https://example.com --out data/example
```

Outputs
-------
- `data/example/pages.jsonl` — crawled pages with extracted text
- `data/example/chunks.jsonl` — chunked text ready for embedding
- `data/example/chroma_db/` — Chroma persisted DB with embeddings
- `data/example/report.json` — short summary report

Security & legal
----------------
Only run this against sites you have explicit permission to crawl. Respect robots.txt and site terms. Remove or redact PII before uploading to any external APIs.
