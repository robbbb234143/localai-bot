# Acme Bakery demo

This folder contains a small demo website used to showcase the embeddable chat widget.

How to run locally

- Start the backend (serves the widget) on port 8000 (from the repo root):

  python -m uvicorn backend.src.api:app --app-dir backend --host 0.0.0.0 --port 8000

- In a separate terminal, start the fake business site (serves the demo page) on port 8080:

  python serve_fake_business.py

- Open http://localhost:8080 in your browser. The chat widget iframe will point to the backend at http://localhost:8000/static/widget/embed.html

If you don't want to run the backend, the page shows a small fallback button indicating the widget is offline.
