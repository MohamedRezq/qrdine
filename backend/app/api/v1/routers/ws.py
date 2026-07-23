"""WebSocket endpoints for real-time order updates."""
import asyncio
import json
import logging
from collections import defaultdict
from uuid import UUID

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)

router = APIRouter()

# In-memory connection registry
# Key: tenant_id or order_id, Value: set of WebSocket connections
_kitchen_connections: dict[str, set[WebSocket]] = defaultdict(set)
_order_connections: dict[str, set[WebSocket]] = defaultdict(set)


@router.websocket('/ws/kitchen/{tenant_id}')
async def kitchen_ws(websocket: WebSocket, tenant_id: str):
    """Staff kitchen display — receives all order status changes for a tenant."""
    await websocket.accept()
    _kitchen_connections[tenant_id].add(websocket)
    try:
        while True:
            # Keep connection alive, listen for pings
            await websocket.receive_text()
    except WebSocketDisconnect:
        _kitchen_connections[tenant_id].discard(websocket)


@router.websocket('/ws/order/{order_id}')
async def order_ws(websocket: WebSocket, order_id: str):
    """Customer order tracking — receives status changes for a specific order."""
    await websocket.accept()
    _order_connections[order_id].add(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        _order_connections[order_id].discard(websocket)


async def broadcast_order_update(tenant_id: str, order_id: str, data: dict) -> None:
    """Broadcast order update to kitchen display and customer tracking."""
    message = json.dumps(data, default=str)

    # Notify kitchen connections
    dead = set()
    for ws in _kitchen_connections.get(str(tenant_id), set()):
        try:
            await ws.send_text(message)
        except Exception:
            dead.add(ws)
    _kitchen_connections[str(tenant_id)] -= dead

    # Notify order-specific connections
    dead = set()
    for ws in _order_connections.get(str(order_id), set()):
        try:
            await ws.send_text(message)
        except Exception:
            dead.add(ws)
    _order_connections[str(order_id)] -= dead
