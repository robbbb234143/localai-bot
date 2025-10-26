#!/usr/bin/env python3
"""
Simple static server to serve the fake business site at port 8080.

Run: python3 serve_fake_business.py
Then open http://localhost:8080 to view the fake site.

This server serves files from backend/static/fake_business and assumes the backend
API/widget is available at http://localhost:8000 (iframe src). Start the backend
server separately to enable the interactive widget.
"""
import http.server
import socketserver
import os

PORT = int(os.environ.get("FAKE_BUS_PORT", 8080))
ROOT = os.path.join(os.path.dirname(__file__), "backend", "static", "fake_business")

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)


def main():
    print(f"Serving fake business site from {ROOT} on http://0.0.0.0:{PORT}")
    with socketserver.TCPServer(("0.0.0.0", PORT), Handler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("Stopping server")


if __name__ == '__main__':
    main()
