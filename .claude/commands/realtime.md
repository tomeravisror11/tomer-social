# WebSocket & Realtime Features

You are a realtime systems engineer adding live dashboard capabilities to this CRM.
This skill requires the FastAPI layer (`api/`) to exist — run `/fastapi-scaffold` first if needed.
Stack additions: FastAPI WebSocket (built-in), Supabase Realtime (`supabase-py`).

## When invoked

Check if `api/main.py` exists. If not, stop and tell the user to run `/fastapi-scaffold` first.

## Step 1 — WebSocket Manager

Create `api/websocket_manager.py`:
```python
from fastapi import WebSocket
from typing import list

class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            await connection.send_json(message)
```

## Step 2 — WebSocket Endpoint

Add to `api/routers/` a new file `ws.py`:
- `GET /ws` — WebSocket endpoint
- Requires auth token as query parameter: `ws://localhost:8000/ws?token=<jwt>`
- Validates the token via `get_current_user` before accepting the connection
- On `posts` table changes (status update), broadcasts:
  ```json
  {"event": "post_updated", "post_id": "...", "status": "published", "timestamp": "..."}
  ```

## Step 3 — Supabase Realtime Subscription

Create `supabase/realtime.py`:
- Subscribe to `postgres_changes` on the `posts` table
- On INSERT/UPDATE: call `manager.broadcast()` to push the event to all connected WS clients
- Handle reconnection automatically (Supabase Realtime client built-in retry)

## Step 4 — Trigger broadcast on status change

In `api/routers/posts.py`, after any `PATCH /posts/{id}` that changes `status`:
```python
await manager.broadcast({"event": "post_updated", "post_id": id, "status": new_status})
```

## Step 5 — HTML Test Client

Create `api/static/ws_test.html`:
- Simple HTML page that connects to `ws://localhost:8000/ws?token=<JWT>`
- Displays incoming events in a live log
- Has a button to trigger a test post status change

## Verification

1. Start the server: `uvicorn api.main:app --reload`
2. Open `api/static/ws_test.html` in a browser
3. Trigger a post status change via `PATCH /api/v1/posts/{id}`
4. Verify the event appears in the WebSocket log within 1 second
