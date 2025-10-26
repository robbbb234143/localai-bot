import os
import asyncio
from dotenv import load_dotenv
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect, Header, HTTPException
from fastapi.responses import JSONResponse, HTMLResponse, StreamingResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from src.rag import get_bot_reply, UpstreamError
import json

load_dotenv()

# Application start time for uptime
from datetime import datetime
APP_START = datetime.utcnow()

# Ensure logs directory exists (used by rag and here)
LOGS_DIR = os.path.join(os.path.dirname(__file__), '..', 'logs')
os.makedirs(LOGS_DIR, exist_ok=True)

# Configure root logger: console + rotating JSON file
import logging
from logging.handlers import RotatingFileHandler

def _json_log_serializer(record: logging.LogRecord) -> str:
    payload = {
        'ts': datetime.utcnow().isoformat() + 'Z',
        'level': record.levelname,
        'name': record.name,
        'msg': record.getMessage(),
    }
    if record.exc_info:
        payload['exc'] = True
    return json.dumps(payload, ensure_ascii=False)

root_logger = logging.getLogger()
if not any(isinstance(h, RotatingFileHandler) for h in root_logger.handlers):
    # Console handler
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(name)s %(message)s'))
    root_logger.addHandler(ch)

    # Rotating file handler that stores JSON lines
    fh = RotatingFileHandler(os.path.join(LOGS_DIR, 'app.log'), maxBytes=5_000_000, backupCount=5, encoding='utf-8')
    fh.setLevel(logging.INFO)
    # override emit to serialize record as JSON
    original_emit = fh.emit
    def emit_json(record):
        try:
            record.msg = _json_log_serializer(record)
            # clear args so logging.Formatter won't attempt %-formatting
            record.args = ()
        except Exception:
            pass
        original_emit(record)
    fh.emit = emit_json
    root_logger.addHandler(fh)

root_logger.setLevel(logging.INFO)

app = FastAPI()

# Configurable CORS via ALLOWED_ORIGINS env var (comma-separated). Default to localhost origins.
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:8000,https://localhost:3000")
allowed = [o.strip() for o in ALLOWED_ORIGINS.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed or ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve frontend static files from the backend/static directory (use absolute
# path so mounting works regardless of the current working directory when
# uvicorn is started). This ensures /static/... maps to backend/static.
STATIC_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'static'))
if not os.path.exists(STATIC_DIR):
    os.makedirs(STATIC_DIR, exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# Optional API key for controlling access to endpoints. If not set, endpoints are open locally.
ADMIN_API_KEY = os.getenv("ADMIN_API_KEY")


def require_api_key(x_api_key: str | None = Header(None)):
    """Raise HTTP 401 if ADMIN_API_KEY is set and header doesn't match."""
    if ADMIN_API_KEY:
        if not x_api_key or x_api_key != ADMIN_API_KEY:
            raise HTTPException(status_code=401, detail="Invalid or missing X-API-KEY header")
    return True


@app.get("/")
async def root():
    # Redirect to the static UI so visiting the root opens the chat client
    return RedirectResponse(url="/static/index.html")


@app.get("/demo_business")
async def demo_index():
    """Redirect legacy demo path to the static demo page.

    This makes the demo accessible at /demo_business/menu.html as well as
    /static/demo_business/menu.html which is convenient for quick demos.
    """
    return RedirectResponse(url="/static/demo_business/menu.html")


@app.get("/demo_business/{path:path}")
async def demo_files(path: str):
    """Redirect any /demo_business/* request to the corresponding static file.

    Example: /demo_business/menu.html -> /static/demo_business/menu.html
    """
    return RedirectResponse(url=f"/static/demo_business/{path}")


@app.get("/health")
async def health():
    """Simple health endpoint with uptime and optional basic stats."""
    uptime = (datetime.utcnow() - APP_START).total_seconds()
    return JSONResponse({"status": "ok", "uptime_seconds": int(uptime), "started_at": APP_START.isoformat() + 'Z'})


@app.post("/chat")
async def chat(request: Request):
    """HTTP fallback endpoint. Accepts JSON { user_message: "..." } and returns { reply: "..." }"""
    try:
        data = await request.json()
        user_message = data.get("user_message") or data.get("message")
        if not user_message:
            return JSONResponse({"error": "No message provided"}, status_code=400)

        # Blocking call; run in threadpool to avoid blocking the event loop
        try:
            reply = await asyncio.to_thread(get_bot_reply, user_message)
            return JSONResponse({"reply": reply})
        except UpstreamError as ue:
            # Return a structured, sanitized error to the client and a proper HTTP status
            payload = {"error_type": "upstream", "code": ue.code, "message": ue.message}
            if getattr(ue, 'retry_after', None) is not None:
                payload['retry_after'] = ue.retry_after
            if getattr(ue, 'error_id', None) is not None:
                payload['error_id'] = ue.error_id
            return JSONResponse(payload, status_code=ue.code)
    except Exception as e:
        print("Error in /chat:", e)
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/stream")
async def stream_chat(request: Request):
    """SSE endpoint that streams the model reply in small chunks.

    Note: This implementation runs the blocking model call in a thread, then streams the
    full reply back to the client in small chunks to simulate streaming. If the upstream
    provider supports real streaming, replace the implementation to forward chunks.
    """
    try:
        data = await request.json()
        user_message = data.get("user_message") or data.get("message")
        if not user_message:
            return JSONResponse({"error": "No message provided"}, status_code=400)

        # Run blocking call in threadpool
        try:
            reply = await asyncio.to_thread(get_bot_reply, user_message)
        except UpstreamError as ue:
            # stream a small error event then finish
            async def error_gen():
                yield f"data: [ERROR]\n\n"
                yield f"data: {ue.message}\n\n"
                yield "event: done\n\n"
            return StreamingResponse(error_gen(), media_type="text/event-stream", status_code=ue.code)

        async def event_generator(text: str):
            # chunk size — tune as desired
            size = 40
            for i in range(0, len(text), size):
                chunk = text[i : i + size]
                yield f"data: {chunk}\n\n"
                await asyncio.sleep(0.03)
            # final event
            yield "event: done\n\n"

        return StreamingResponse(event_generator(reply), media_type="text/event-stream")
    except Exception as e:
        print("Error in /stream:", e)
        return JSONResponse({"error": str(e)}, status_code=500)


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """Simple WebSocket endpoint: receives plain text messages and sends back bot replies."""
    # optional token via query param 'token' — check if ADMIN_API_KEY is set
    token = websocket.query_params.get("token")
    if ADMIN_API_KEY and token != ADMIN_API_KEY:
        await websocket.close(code=1008)
        return

    await websocket.accept()
    try:
        while True:
            msg = await websocket.receive_text()
            # run blocking network call in a thread so event loop isn't blocked
            try:
                reply = await asyncio.to_thread(get_bot_reply, msg)
                await websocket.send_text(reply)
            except UpstreamError as ue:
                # send structured JSON over WebSocket so client can show a toast
                payload = {"type": "error", "code": ue.code, "message": ue.message}
                if getattr(ue, 'retry_after', None) is not None:
                    payload['retry_after'] = ue.retry_after
                if getattr(ue, 'error_id', None) is not None:
                    payload['error_id'] = ue.error_id
                await websocket.send_text(json.dumps(payload))
    except WebSocketDisconnect:
        print("WebSocket client disconnected")
