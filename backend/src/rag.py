import os
import logging
import uuid
import requests
import json
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# Module logger
logger = logging.getLogger(__name__)

# Read env vars (must be set in backend/.env or environment)
OPENAI_KEY = os.getenv("OPENAI_API_KEY")
BASE_URL = os.getenv("OPENAI_BASE_URL")
MODEL = os.getenv("OPENAI_MODEL")

DEMO_MODE = False
if not OPENAI_KEY or not BASE_URL or not MODEL:
    # For demo purposes we don't force the process to exit. Instead we run in
    # "demo mode" where get_bot_reply returns a canned reply so the UI can be
    # exercised without valid upstream credentials. In production you should
    # provide the required env vars and remove this fallback.
    logger.warning("Missing required env vars: OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL - running in DEMO_MODE")
    DEMO_MODE = True


class UpstreamError(Exception):
    """Raise this when the upstream model call fails in a way the client should be
    notified about. Contains HTTP-like `code`, a short `message`, an optional
    `retry_after` (seconds) and an `error_id` (short id) that can be used to
    locate logs server-side.
    """
    def __init__(self, code: int, message: str, retry_after: int | None = None, error_id: str | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.retry_after = retry_after
        self.error_id = error_id or uuid.uuid4().hex[:8]


def get_bot_reply(user_message: str) -> str:
    """Send a request to OpenRouter / OpenAI-compatible endpoint and return the bot reply.

    This function is synchronous and performs a blocking HTTP request. The caller may run
    it in a threadpool if used from an async context.
    """
    # If we're in demo mode, return a harmless canned reply so the UI is usable
    # without upstream access. This mirrors a simple domain-aware response.
    if DEMO_MODE:
        return f"(Demo) Handy Helper Man: I don't have upstream model access in this demo, but I can help with: {user_message[:200]}"

    headers = {
        "Authorization": f"Bearer {OPENAI_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": MODEL,
        # prefer messages format (OpenAI-compatible) which OpenRouter supports
        "messages": [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": user_message},
        ],
    }

    base = BASE_URL.rstrip('/')

    def write_error_log(error_id, code, message, user_message, details=None):
        """Append a JSON line to backend/logs/errors.jsonl with structured info for diagnostics."""
        try:
            logs_dir = os.path.join(os.path.dirname(__file__), '..', 'logs')
            os.makedirs(logs_dir, exist_ok=True)
            path = os.path.join(logs_dir, 'errors.jsonl')
            entry = {
                'ts': datetime.utcnow().isoformat() + 'Z',
                'error_id': error_id,
                'code': code,
                'message': message,
                'user_message': (user_message or '')[:1000],
                'details': details or {}
            }
            with open(path, 'a', encoding='utf-8') as f:
                f.write(json.dumps(entry, ensure_ascii=False) + '\n')
        except Exception:
            logger.exception('Failed to write error log')

    # Try the preferred messages payload first. If the upstream returns a non-2xx
    # response, attempt a fallback payload format ("input": "...") which some
    # OpenRouter models accept.
    try:
        resp = requests.post(f"{base}/chat/completions", json=payload, headers=headers, timeout=30)
    except requests.exceptions.RequestException as e:
        err_id = uuid.uuid4().hex[:8]
        logger.exception("Network error when calling model (primary payload) | id=%s", err_id)
        # transient network issue — suggest a short retry
        write_error_log(err_id, 503, 'Network error (primary)', user_message, {'exception': str(e)})
        raise UpstreamError(503, "Upstream request failed (network error).", retry_after=5, error_id=err_id)

    error_body = None
    try:
        if resp.ok:
            data = resp.json()
        else:
            # capture body for server-side debugging and attempt fallback
            error_body = resp.text
            logger.warning("Upstream returned non-2xx (primary). status=%s body=%s", resp.status_code, error_body[:1000])
            # fallback payload: simple input string
            fallback_payload = {"model": MODEL, "input": user_message}
            try:
                resp2 = requests.post(f"{base}/chat/completions", json=fallback_payload, headers=headers, timeout=30)
                if resp2.ok:
                    data = resp2.json()
                else:
                    # both attempts failed — log details but raise sanitized error
                    err_id = uuid.uuid4().hex[:8]
                    logger.error("Upstream both attempts failed. id=%s primary: %s | fallback: %s", err_id, resp.text[:1000], resp2.text[:1000])
                    write_error_log(err_id, resp.status_code, 'Upstream HTTP error', user_message, {'primary': resp.text[:2000], 'fallback': resp2.text[:2000]})
                    # upstream returned an HTTP error, not necessarily transient; suggest client retry after 30s
                    raise UpstreamError(502, f"Model service returned HTTP {resp.status_code}.", retry_after=30, error_id=err_id)
            except requests.exceptions.RequestException as ex:
                err_id = uuid.uuid4().hex[:8]
                logger.exception("Network error when calling model (fallback payload) | id=%s", err_id)
                write_error_log(err_id, 503, 'Network error (fallback)', user_message, {'exception': str(ex)})
                raise UpstreamError(503, "Upstream request failed (network error on fallback).", retry_after=10, error_id=err_id)
    except ValueError:
        # non-JSON response — log the body and raise a short message
        err_id = uuid.uuid4().hex[:8]
        body = getattr(resp, 'text', '')
        logger.warning("Non-JSON response from upstream: id=%s status=%s body=%s", err_id, getattr(resp, 'status_code', 'N/A'), body[:1000])
        write_error_log(err_id, getattr(resp, 'status_code', 'N/A'), 'Non-JSON response', user_message, {'body': body[:2000]})
        raise UpstreamError(502, f"Upstream returned unexpected (non-JSON) response (status {getattr(resp, 'status_code', 'N/A')}).", error_id=err_id)

    # Defensive parsing: OpenRouter responses may vary in shape. Try common shapes.
    # 1) OpenRouter style: { output: [ { content: [ { text: '...' } ] } ] }
    try:
        out = data.get("output")
        if out and isinstance(out, list):
            c = out[0].get("content") if isinstance(out[0], dict) else None
            if c and isinstance(c, list) and len(c) > 0:
                text = c[0].get("text")
                if text:
                    return text
    except Exception:
        logger.exception("Error parsing OpenRouter-style response")

    # 2) OpenAI chat completions style: { choices: [ { message: { content: '...' } } ] }
    try:
        choices = data.get("choices")
        if choices and isinstance(choices, list) and len(choices) > 0:
            msg = choices[0].get("message")
            if msg and isinstance(msg, dict):
                content = msg.get("content") or msg.get("content", {}).get("text")
                if isinstance(content, str):
                    return content
    except Exception:
        logger.exception("Error parsing OpenAI-style response")

    # 3) plain 'text' field
    if isinstance(data, dict) and data.get("text"):
        return data.get("text")

    # Unexpected shape — log the raw data (truncated) and raise a short message.
    err_id = uuid.uuid4().hex[:8]
    try:
        logger.warning("Unexpected response shape from upstream: id=%s %s", err_id, str(data)[:1000])
    except Exception:
        logger.warning("Unexpected response shape from upstream (unable to stringify) id=%s", err_id)
    write_error_log(err_id, 502, 'Unexpected response shape', user_message, {'data_sample': str(data)[:2000]})
    raise UpstreamError(502, "Unexpected response shape from model.", error_id=err_id)

