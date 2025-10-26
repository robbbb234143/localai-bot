# Embedding the LocalAI chatbot into an existing website

Goal: make it trivial to add a chat UI to an already-existing website with a single script tag.

Files added
- `backend/static/widget/loader.js` — a small script you can host on your backend and include from any website. It injects a floating chat button and opens an iframe pointing to the embed page.
- `backend/static/widget/embed.html` — iframe page served by the backend that loads the real chat UI at `/static/index.html`.

Quick usage

1. Host the backend somewhere public (e.g., https://chat.example.com). Make sure CORS is configured appropriately and your service is reachable.

2. Add this single line to the site where you want the widget (replace the domain):

```html
<script src="https://chat.example.com/static/widget/loader.js" data-backend="https://chat.example.com"></script>
```

What this does
- The loader script inserts a floating button into the page. When clicked it opens an iframe that points to `https://chat.example.com/static/widget/embed.html` which itself loads the chat UI.
- The UI is fully served from your backend (no secrets required in the client). The host site only needs to include the script tag.

Security considerations
- Do not put API keys or secrets into the embed script or page. Keep keys on the backend.
- If you restrict access by `ADMIN_API_KEY`, you can allow embedding by adding the host origin to `ALLOWED_ORIGINS` and serve the widget only to allowed domains.
- If you need per-site authentication, implement a server-side flow that issues a short-lived session token which the embed page exchanges (e.g., via a cookie or query param) to access the model endpoints.

Customization
- Colors and sizes are defined inside `loader.js`. Copy the file into your own hosting and adjust styles as needed.
- For stronger integration, you can open the embed in a full window or expand the iframe — the loader is intentionally minimal.

Limitations and notes
- The embed iframe loads `/static/index.html` — it expects the backend to host the full chat client at that path. If you modify the client, ensure the embed remains compatible (CORS, messaging).
- The loader uses `postMessage` to support a basic `close` message from the embed. You can extend this protocol for richer integration (send initial context, current user id, etc.).

Next steps I can implement
- Add a small server-side token endpoint so the embedding site can request a short-lived token for per-site authentication.
- Provide a CDN-ready, minified `loader.js` and a versioned path for stable embedding.
- Add a small configuration object so the embedding site can set initial prompt/context (passed via postMessage to the iframe).

Tell me which of the next steps you'd like and I will implement it.
