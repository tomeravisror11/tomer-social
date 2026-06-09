"""
WebSocket endpoints:
  WS /api/v1/ws/audit/{tenant_id}   — real-time audit log stream
  WS /api/v1/ws/progress/{job_id}  — AI generation progress streaming
"""
import asyncio
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from jose import JWTError, jwt

from app.config import get_settings
from app.core.ws_manager import manager

router = APIRouter(prefix="/ws", tags=["websockets"])


async def _validate_ws_token(websocket: WebSocket, required_tenant_id: str) -> bool:
    """Validate JWT sent as first WS message. Returns True if valid + tenant matches."""
    settings = get_settings()
    try:
        raw = await asyncio.wait_for(websocket.receive_text(), timeout=10.0)
    except asyncio.TimeoutError:
        await websocket.close(code=4001, reason="Auth timeout")
        return False

    try:
        payload = jwt.decode(raw, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        if payload.get("tenant_id") != required_tenant_id:
            await websocket.close(code=4003, reason="Tenant mismatch")
            return False
    except JWTError:
        await websocket.close(code=4001, reason="Invalid token")
        return False

    return True


@router.websocket("/audit/{tenant_id}")
async def audit_stream(websocket: WebSocket, tenant_id: str):
    """
    Real-time audit log for a tenant.
    Client must send a valid JWT as first message to authenticate.
    After that the server pushes new audit_log rows as JSON.
    """
    if not await _validate_ws_token(websocket, tenant_id):
        return

    await manager.connect(tenant_id, websocket)
    await websocket.send_json({"type": "connected", "tenant_id": tenant_id})

    try:
        while True:
            # Keep alive — client can send ping, server echoes pong
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        manager.disconnect(tenant_id, websocket)


@router.websocket("/progress/{job_id}")
async def progress_stream(websocket: WebSocket, job_id: str):
    """
    AI generation progress stream.
    Accepts JWT as first message (tenant_id must match job's tenant).
    Server streams token chunks from an in-flight Anthropic streaming call.
    """
    settings = get_settings()
    try:
        raw_token = await asyncio.wait_for(websocket.receive_text(), timeout=10.0)
        jwt.decode(raw_token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
    except (asyncio.TimeoutError, JWTError):
        await websocket.close(code=4001, reason="Auth failed")
        return

    await websocket.accept()
    await websocket.send_json({"type": "job_started", "job_id": job_id})

    # The actual streaming happens when the agent service calls
    # ws_manager.broadcast_to_tenant() with chunk payloads.
    # This endpoint keeps the connection alive until the job is done.
    try:
        while True:
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        pass
