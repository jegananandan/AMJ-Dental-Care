import asyncio
from typing import Optional, Set
from fastapi import WebSocket


class AdminConnectionManager:
    def __init__(self):
        self.active_connections: Set[WebSocket] = set()
        self.loop: Optional[asyncio.AbstractEventLoop] = None

    async def connect(self, websocket: WebSocket):
        self.loop = asyncio.get_running_loop()
        await websocket.accept()
        self.active_connections.add(websocket)

    def register_authenticated(self, websocket: WebSocket):
        try:
            self.loop = asyncio.get_running_loop()
        except RuntimeError:
            pass
        self.active_connections.add(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.discard(websocket)

    async def broadcast(self, message: dict):
        disconnected = []
        for connection in list(self.active_connections):
            try:
                await connection.send_json(message)
            except Exception:
                disconnected.append(connection)
        for conn in disconnected:
            self.active_connections.discard(conn)

    def broadcast_sync(self, message: dict):
        """Thread-safe broadcast from sync FastAPI route handlers."""
        try:
            running_loop = asyncio.get_running_loop()
            running_loop.create_task(self.broadcast(message))
            return
        except RuntimeError:
            pass

        if self.loop and self.loop.is_running():
            asyncio.run_coroutine_threadsafe(self.broadcast(message), self.loop)


ws_manager = AdminConnectionManager()
