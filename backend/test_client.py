"""Simple test client to exercise the HTTP /chat endpoint.

Run this while the server is running:

python test_client.py "Hello from test client"
"""
import sys
import requests

API_URL = "http://localhost:8000/chat"


def main():
    if len(sys.argv) < 2:
        print("Usage: python test_client.py \"your message\"")
        return

    msg = sys.argv[1]
    try:
        resp = requests.post(API_URL, json={"user_message": msg}, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        print("Reply:", data.get("reply") or data)
    except Exception as e:
        print("Request failed:", e)


if __name__ == '__main__':
    main()
