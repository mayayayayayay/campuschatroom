
# Campus Chat Room - WebSocket Protocol

## 1. Connection

The server uses FastAPI and WebSockets for real-time
communication between users.

Default server port: 8000

WebSocket endpoint:

ws://SERVER_IP:8000/ws/{room_id}?token=ACCESS_TOKEN

The access token is obtained through the REST login endpoint.

The server validates the token, user identity, and room
membership before accepting a WebSocket connection.

## 2. Message Format

All application-level WebSocket messages use JSON.

### Client-to-Server Message

{
    "client_id": "unique-message-id",
    "content": "Hello everyone"
}

The client_id identifies a message and supports duplicate
prevention when a client retries sending.

### Server Acknowledgement

{
    "type": "ack",
    "client_id": "unique-message-id",
    "id": 123
}

The acknowledgement confirms that the message has been
stored or recognized as an existing message.

### Server Message Broadcast

{
    "type": "message",
    "id": 123,
    "client_id": "unique-message-id",
    "room_id": 1,
    "sender": "username",
    "content": "Hello everyone"
}

Additional stored message fields may also be included.

New messages are broadcast to connected users in the room,
including the sender.

Duplicate messages are not broadcast again.

## 3. Presence Events

{
    "type": "presence",
    "room_id": 1,
    "online": 2
}

Presence events report the number of unique connected
users in a room.

Multiple connections belonging to the same user are
counted as one online user.

Presence updates are serialized using a room-level lock.

## 4. Typing Indicator

Client request:

{
    "type": "typing"
}

Server broadcast:

{
    "type": "typing",
    "room_id": 1,
    "sender": "username"
}

Typing events are temporary and are not stored in
the database.

The client is responsible for limiting typing requests
and ignoring its own typing notifications.

## 5. Error Handling

{
    "type": "error",
    "detail": "Error description"
}

The server validates incoming JSON, message identifiers,
message content, authentication, and room access.

Unauthorized connections are rejected.

## 6. Connection Management

The connection manager maintains:

- Active WebSocket connections grouped by room.
- Individual sending locks for each connection.
- User identities associated with connections.
- Presence locks for individual rooms.

Messages are sent concurrently to room members.

Each connection has a two-second sending timeout,
including the time spent waiting for its sending lock.

Failed connections are removed from the connection
manager, and socket closure is attempted.

Removed connections are checked before queued messages
are sent.

## 7. Heartbeat and Recovery

The Uvicorn server is configured with:

- Ping interval: 5 seconds.
- Ping timeout: 5 seconds.

These WebSocket protocol-level heartbeat frames help
detect unresponsive clients.

Disconnected clients are removed from the active
connection registry.

Clients can reconnect and request missed message history
through the REST API.

## 8. Message Reliability

Messages are stored before acknowledgements are sent.

Unique client message identifiers support duplicate
prevention during retries.

Only newly stored messages are broadcast.

If acknowledgement delivery fails after storage,
the server still attempts to broadcast the stored message
to the remaining connected users.

## 9. Frontend Integration

The frontend is served from the client directory.

Available endpoints:

- / : Chat frontend.
- /health : Server health status.
- /docs : Swagger API documentation.
- /api/... : REST API endpoints.
- /ws/{room_id} : WebSocket endpoint.

API and WebSocket routes are registered before the
frontend static file mount.

## 10. Running the Server

From the project root:

python -m uvicorn server.main:app --host 0.0.0.0 --port 8000 --ws-ping-interval 5 --ws-ping-timeout 5

Devices on the same Wi-Fi network can access the server
using the host computer's IPv4 address and port 8000.

The host firewall must permit the required local
network connection.

## 11. Testing

Implemented tests cover:

- Connection registration and removal.
- Room broadcasting.
- Unique online user counting.
- Slow client handling.
- Sending lock timeouts.
- Queued message protection.
- Concurrent presence updates.
- Live WebSocket communication.
- Message acknowledgements.
- Message reliability.
- Heartbeat timeout detection.
- Live typing event delivery.
- Simulated acknowledgement failure recovery.
- Static frontend file serving.
- Local network accessibility.

## 12. Integration Notes

The frontend implementation and final cross-device
chat testing require integration with the other
students' branches.

Acknowledgement failure recovery has been verified
using a simulated failure.

Actual failed-send behavior under physical network
failure remains an additional integration test.
