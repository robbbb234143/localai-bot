"""Ingestion orchestration CLI.

Usage:
  python ingest.py --url https://example.com --out data/client_example

This script will: crawl the site, extract text, chunk it, produce embeddings, store them in Chroma, and write a short findings report.

IMPORTANT: Do not run this against sites you don't have permission to scrape. Respect robots.txt and site terms.
"""
import argparse
import os
import json
from pathlib import Path

from crawler import crawl_site
from extractor import pages_to_chunks
from embedder import embed_and_store


def ensure_dir(p: Path):
    p.mkdir(parents=True, exist_ok=True)


def write_report(out_dir: Path, report: dict):
    with open(out_dir / "report.json", "w") as f:
        json.dump(report, f, indent=2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True, help="Base URL to crawl")
    parser.add_argument("--out", default="data/ingest_out", help="Output directory")
    parser.add_argument("--max-pages", type=int, default=300)
    parser.add_argument("--chunk-tokens", type=int, default=600)
    parser.add_argument("--overlap-tokens", type=int, default=120)
    args = parser.parse_args()

    out_dir = Path(args.out)
    ensure_dir(out_dir)

    print(f"Crawling {args.url} (max_pages={args.max_pages})")
    pages = crawl_site(args.url, max_pages=args.max_pages)
    pages_file = out_dir / "pages.jsonl"
    with open(pages_file, "w", encoding="utf-8") as f:
        for p in pages:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")

    print(f"Extracting + chunking (chunk_tokens={args.chunk_tokens}, overlap={args.overlap_tokens})")
    chunks = pages_to_chunks(pages, max_tokens=args.chunk_tokens, overlap=args.overlap_tokens)
    chunks_file = out_dir / "chunks.jsonl"
    with open(chunks_file, "w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")

    print(f"Embedding and storing in Chroma (persist dir: {out_dir / 'chroma_db'})")
    embed_and_store(chunks, persist_directory=str(out_dir / "chroma_db"))

    report = {
        "base_url": args.url,
        "pages_crawled": len(pages),
        "chunks_created": len(chunks),
        "chroma_dir": str(out_dir / "chroma_db"),
    }
    write_report(out_dir, report)
    print("Ingestion finished. Report written to", out_dir / "report.json")


if __name__ == "__main__":
    main()
