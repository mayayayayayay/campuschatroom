
import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from server.manager import manager
from server.common import decode_access_token
from server.db import get_user_by_id, get_rooms, save_message


router = APIRouter()


@router.websocket("/ws/{room_id}")
async def websocket_endpoint(websocket: WebSocket, room_id: int):

    # Authenticate the user
    token = websocket.query_params.get("token")

    if not token:
        await websocket.close(code=1008)
        return

    payload = decode_access_token(token)

    if payload is None:
        await websocket.close(code=1008)
        return

    user_id = payload["user_id"]

    user = await asyncio.to_thread(get_user_by_id, user_id)

    if user is None:
        await websocket.close(code=1008)
        return

    # Check room membership
    rooms = await asyncio.to_thread(get_rooms, user_id)

    if not any(room["room_id"] == room_id for room in rooms):
        await websocket.close(code=1008)
        return

    # Register the connection
    await manager.connect(websocket, room_id)

    try:
        while True:

            # Receive a message from the client
            data = await websocket.receive_json()

            if not isinstance(data, dict):
                await websocket.send_json({
                    "type": "error",
                    "detail": "Invalid message format."
                })
                continue

            client_id = data.get("client_id")
            content = data.get("content")

            # Validate message fields
            if (
                not isinstance(client_id, str)
                or not client_id.strip()
                or not isinstance(content, str)
                or not content.strip()
            ):
                await websocket.send_json({
                    "type": "error",
                    "detail": "Message ID and content are required."
                })
                continue

            # Save the message
            try:
                result = await asyncio.to_thread(
                    save_message,
                    client_id,
                    user_id,
                    room_id,
                    content
                )

            except ValueError as error:
                await websocket.send_json({
                    "type": "error",
                    "detail": str(error)
                })
                continue

            message = result["message"]

            # Confirm successful storage
            await websocket.send_json({
                "type": "ack",
                "client_id": client_id,
                "id": message["id"]
            })

            # Broadcast only newly created messages
            if result["created"]:
                await manager.broadcast(room_id, {
                    "type": "message",
                    **message,
                    "sender": user["username"]
                })

    except WebSocketDisconnect:
        pass

    finally:
        manager.disconnect(websocket, room_id)
