# Contributing to Handy Helper Man (backend)

Thanks for helping improve the backend for Handy Helper Man. This document describes the developer processes and procedures we follow to keep the repo clean, tests valuable, and contributions easy to review.

## Quick setup (local development)

1. Create a Python virtual environment and install deps:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Copy the example `.env` and provide values:

```bash
cp .env.example .env
# Edit .env and set OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL
```

3. Run the app locally from the repo root:

```bash
# start server on port 8000
.venv/bin/python -m uvicorn src.api:app --app-dir backend --host 0.0.0.0 --port 8000 --reload
```

4. Open http://127.0.0.1:8000/static/index.html in your browser.

## Running tests

Run the unit tests (pytest):

```bash
source .venv/bin/activate
pytest -q
```

Tests run in CI for pull requests.

## Adding features and PR workflow

- Create a branch off `main` named `feature/short-description` or `fix/short-description`.
- Keep changes small and focused per PR (one feature/fix at a time).
- Update or add tests for behavioral changes. New functionality should include at least one unit/integration test when reasonable.
- Run linters and tests locally before pushing.

When opening a PR:

- Provide a short description of the change and motivation.
- Mention any environment/configuration changes (new env vars, Docker changes).
- If the change affects the public API or user experience, include short notes about migration or compatibility.

## Environment and secrets

- Do NOT commit `.env` files or API keys into the repository.
- Use `backend/.env.example` to show the variables required.
- CI uses repository secrets for any private artifacts. If adding a new secret for CI, document it in the PR.

## Docker

A `Dockerfile` exists in the `backend/` folder. The simplest local build/test flow:

```bash
# From repo root
docker build -t localai-bot-backend -f backend/Dockerfile .
# run (make sure to provide env vars or mount a file)
docker run --env-file backend/.env -p 8000:8000 localai-bot-backend
```

CI will optionally build and validate the image for PRs when configured.

## Coding style

- Keep code readable and idiomatic Python.
- Use small helper functions; prefer clarity over cleverness.
- Write tests for non-trivial logic and network interactions (mock upstreams as needed).

## Security and data handling

- Don't log secret information (API keys, tokens).
- Sanitize and limit upstream error content returned to the browser. Avoid exposing raw upstream payloads.
- For the frontend, sanitize HTML when rendering markdown (we use DOMPurify in the client). Consider server-side sanitization if the frontend will render untrusted HTML.

## Debugging with error IDs

When the backend encounters upstream errors (network issues, unexpected responses, or HTTP errors), it generates a short `error_id` (8 hex chars) and logs a structured JSON entry to `backend/logs/errors.jsonl`.

To find the full diagnostic for an `error_id` (e.g. `deadbeef`):

```bash
# from repo root
grep deadbeef backend/logs/errors.jsonl | tail -n 20
```

Each line in `errors.jsonl` is a JSON object with these fields:
- `ts` — ISO timestamp (UTC)
- `error_id` — the short id
- `code` — HTTP-ish numeric code (502, 503, etc.)
- `message` — short message
- `user_message` — truncated user input (first ~1000 chars)
- `details` — object with diagnostic details (truncated upstream bodies, exception text)

This allows you to safely show the `error_id` to users and reference it when looking up server logs without exposing raw upstream bodies in the UI.

## CI and release notes

- The repository has a GitHub Actions workflow that runs tests on push/PR. Keep tests fast and deterministic where possible.
- For releases, include a changelog entry and briefly describe any migration steps.

## Questions

If you're unsure about process or technical decisions, open a PR or issue and tag the maintainers for a short design discussion.
