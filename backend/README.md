## How to run the backend locally
Start command:
`python -m uvicorn src.api:app --reload --port 8000 --host 0.0.0.0 --app-dir backend`
## Deploying frontend to GitHub Pages and backend to GitHub Container Registry (GHCR)

This repository includes GitHub Actions workflows to automatically:
- publish the static frontend located at `backend/static` to GitHub Pages on pushes to `main` (`.github/workflows/frontend-gh-pages.yml`)
- build the backend Docker image and push it to the GitHub Container Registry (GHCR) (`.github/workflows/build-and-push-backend.yml`)

What you need to enable
1. In your repository Settings → Secrets & variables → Actions add a secret named `GHCR_TOKEN` containing a Personal Access Token (classic) or fine-grained token with the `write:packages` permission so the workflow can push images to GHCR. The workflow uses `${{ secrets.GHCR_TOKEN }}`.
2. Ensure GitHub Pages is enabled in the repository Settings (Pages → source: gh-pages branch). The `frontend-gh-pages` workflow will publish to the `gh-pages` branch.

Notes
- The Pages workflow publishes the contents of `backend/static` (no additional build step). If your app requires a separate build for the frontend, we can adjust the workflow to run `npm ci` and `npm run build`.
- The Docker workflow tags images as `ghcr.io/<ORG>/localai-bot-backend:latest` and `ghcr.io/<ORG>/localai-bot-backend:<sha>`; update your deploy scripts to pull the image from GHCR.
- A sample `deploy/docker-compose.yml` is included as an example `docker-compose` file for running the image on a VM. Edit `YOUR_GITHUB_ORG` and the `.env` file as needed.

If you'd like, I can also add an additional workflow to automatically deploy the built image to a VPS over SSH (requires adding an SSH deploy key as a secret). For now the workflows are configured to build & publish; you will need to add the `GHCR_TOKEN` secret to enable pushing images.
# Handy Helper Man (backend)

This is a minimal FastAPI backend that proxies text chat to OpenRouter (OpenAI-compatible) models such as Nemotron Nano 9B V2.

Features
- HTTP POST `/chat` endpoint (fallback)
- WebSocket `/ws` endpoint for realtime/low-latency replies
- Simple browser UI served from `/static/index.html`

Requirements
- Python 3.10+
- The Python packages listed in `requirements.txt`.

Quick start (from `backend/` directory)

1. Create and activate a venv

```bash
python -m venv .venv
source .venv/bin/activate
```

2. Install dependencies

```bash
pip install -r requirements.txt
```

3. Copy `.env.example` to `.env` and set your OpenRouter API key

```bash
cp .env.example .env
# edit .env and set OPENAI_API_KEY
```

4. Run the app

```bash
uvicorn src.api:app --reload --port 8000 --host 0.0.0.0
```

5. Open the UI

http://localhost:8000/static/index.html

Notes and tips
- The code uses `python-dotenv` to load environment variables from `.env`. Ensure `.env` is present in the `backend/` folder when running.
- For light local use the synchronous `get_bot_reply` call is fine. For heavier load consider converting the model call to an async streaming implementation.
- Backups of original files were created with `.bak` extensions in the same directories.

Security
- Do not commit your `.env` with real API keys.
- This example allows CORS from anywhere; restrict `allow_origins` before deploying publicly.

Added in this change
- SSE-like streaming endpoint at `POST /stream` (simulates streaming by sending chunks).
- Optional API key auth via `ADMIN_API_KEY` environment variable. When set, provide the key in `X-API-KEY` header for `/chat` and `/stream`, or as `?token=` query param for the WebSocket.
- Dockerfile to build the backend container (`backend/Dockerfile`).
- GitHub Actions CI workflow at `.github/workflows/ci.yml` which installs deps and runs `pytest`.
- Tests under `backend/tests/test_api.py` using `pytest` and `TestClient`.

Docker

Build and run the Docker image from the repository root:

```bash
docker build -t localai-bot-backend -f backend/Dockerfile backend/
docker run -p 8000:8000 --env-file backend/.env localai-bot-backend
```

Run tests locally

```bash
cd backend
pytest -q
```

Looking up error logs by error_id

When the backend encounters upstream errors it writes a structured JSON line to `backend/logs/errors.jsonl`.
To inspect an error with id `deadbeef`:

```bash
python backend/logs/read_errors.py deadbeef
# or (simple grep)
grep deadbeef backend/logs/errors.jsonl | tail -n 20
```

The JSON contains `ts`, `error_id`, `code`, `message`, `user_message` and `details` to help diagnose upstream failures.
