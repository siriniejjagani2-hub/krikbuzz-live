import asyncio
from fastapi import WebSocket


class ConnectionManager:

    def __init__(self):
        self.active_connections = {}
        self.lock = asyncio.Lock()

    async def connect(self, match_id: str, websocket: WebSocket):
        await websocket.accept()

        if match_id not in self.active_connections:
            self.active_connections[match_id] = set()

        self.active_connections[match_id].add(websocket)

    def disconnect(self, match_id: str, websocket: WebSocket):
        connections = self.active_connections.get(match_id)

        if connections is not None:
            connections.discard(websocket)

            if not connections:
                self.active_connections.pop(match_id, None)

    async def send_message(self, websocket: WebSocket, message: dict):
        await asyncio.wait_for(
            websocket.send_json(message),
            timeout=0.8
        )

    async def broadcast(self, match_id: str, message: dict):
        async with self.lock:
            connections = list(
                self.active_connections.get(match_id, set())
            )

            results = await asyncio.gather(
                *[
                    self.send_message(websocket, message)
                    for websocket in connections
                ],
                return_exceptions=True
            )

            for websocket, result in zip(connections, results):
                if isinstance(result, Exception):
                    self.disconnect(match_id, websocket)


manager = ConnectionManager()