
import asyncio

from fastapi import WebSocket


class ConnectionManager:

    def __init__(self):
        self.active_connections = {}
        self.send_locks = {}
        self.connection_users = {}

    async def connect(
        self, websocket: WebSocket, room_id: int,
        user_id: int = None
    ):
        await websocket.accept()

        if room_id not in self.active_connections:
            self.active_connections[room_id] = set()

        self.active_connections[room_id].add(websocket)
        self.send_locks[websocket] = asyncio.Lock()
        self.connection_users[websocket] = user_id

    def disconnect(self, websocket: WebSocket, room_id: int):
        if room_id in self.active_connections:
            self.active_connections[room_id].discard(websocket)

            if not self.active_connections[room_id]:
                del self.active_connections[room_id]

        self.send_locks.pop(websocket, None)
        self.connection_users.pop(websocket, None)

    def is_connected(self, websocket: WebSocket, room_id: int):
        return websocket in self.active_connections.get(
            room_id, set()
        )

    async def close_connection(
        self, websocket: WebSocket, room_id: int
    ):
        self.disconnect(websocket, room_id)

        try:
            await asyncio.wait_for(
                websocket.close(code=1011),
                timeout=2.0
            )
        except Exception:
            pass

    async def send_personal_message(
        self, websocket: WebSocket, message: dict
    ):
        lock = self.send_locks.get(websocket)

        if lock is None:
            return

        async with lock:
            await asyncio.wait_for(
                websocket.send_json(message),
                timeout=2.0
            )

    async def broadcast(self, room_id: int, message: dict):
        while True:
            previous_count = self.online_user_count(room_id)

            connections = list(
                self.active_connections.get(room_id, set())
            )

            async def send_to_client(websocket):
                try:
                    await self.send_personal_message(
                        websocket, message
                    )
                except Exception:
                    await self.close_connection(
                        websocket, room_id
                    )

            await asyncio.gather(
                *(send_to_client(ws) for ws in connections)
            )

            current_count = self.online_user_count(room_id)

            if current_count == previous_count:
                break

            message = {
                "type": "presence",
                "room_id": room_id,
                "online": current_count
            }

    def connection_count(self):
        return sum(
            len(connections)
            for connections in self.active_connections.values()
        )

    def online_user_count(self, room_id: int = None):
        if room_id is None:
            connections = self.connection_users.keys()
        else:
            connections = self.active_connections.get(
                room_id, set()
            )

        users = {
            self.connection_users.get(ws)
            for ws in connections
            if self.connection_users.get(ws) is not None
        }

        return len(users)

    async def broadcast_presence(self, room_id: int):
        await self.broadcast(room_id, {
            "type": "presence",
            "room_id": room_id,
            "online": self.online_user_count(room_id)
        })


manager = ConnectionManager()
