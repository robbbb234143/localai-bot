"""Simple site crawler and HTML text extractor.

Produces a list of dicts: {"url": url, "text": extracted_text}
"""
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin
from collections import deque
import time
import trafilatura


def fetch_text_from_url(url, timeout=15):
    r = requests.get(url, timeout=timeout)
    r.raise_for_status()
    # try trafilatura for better extraction
    txt = trafilatura.extract(r.text, url=url)
    if txt:
        return txt
    soup = BeautifulSoup(r.text, "html.parser")
    for s in soup(["script", "style", "noscript"]):
        s.decompose()
    return soup.get_text(separator="\n")


def crawl_site(base_url, max_pages=200):
    visited = set()
    q = deque([base_url])
    out = []
    origin = urlparse(base_url).netloc
    while q and len(visited) < max_pages:
        url = q.popleft()
        if url in visited:
            continue
        try:
            txt = fetch_text_from_url(url)
        except Exception as e:
            # skip unreachable pages
            print("skip", url, e)
            continue
        visited.add(url)
        out.append({"url": url, "text": txt})
        # discover links
        try:
            r = requests.get(url, timeout=10)
            soup = BeautifulSoup(r.text, "html.parser")
            for a in soup.find_all("a", href=True):
                href = urljoin(url, a['href'])
                parsed = urlparse(href)
                if parsed.netloc and parsed.netloc.endswith(origin):
                    if href not in visited:
                        q.append(href)
            time.sleep(0.2)
        except Exception:
            pass
    return out
