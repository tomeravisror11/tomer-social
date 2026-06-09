"""
WebSocket connection manager.
Manages per-tenant connections so broadcasts reach only the right tenant's clients.
"""
from collections import defaultdict

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self):
        # tenant_id (str) → list of active WebSockets
        self._connections: dict[str, list[WebSocket]] = defaultdict(list)

    async def connect(self, tenant_id: str, ws: WebSocket) -> None:
        await ws.accept()
        self._connections[tenant_id].append(ws)

    def disconnect(self, tenant_id: str, ws: WebSocket) -> None:
        try:
            self._connections[tenant_id].remove(ws)
        except ValueError:
            pass
        if not self._connections[tenant_id]:
            del self._connections[tenant_id]

    async def broadcast_to_tenant(self, tenant_id: str, message: dict) -> None:
        dead: list[WebSocket] = []
        for ws in list(self._connections.get(tenant_id, [])):
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(tenant_id, ws)

    def connection_count(self, tenant_id: str) -> int:
        return len(self._connections.get(tenant_id, []))


# Singleton — imported by websockets.py router
manager = ConnectionManager()
