"""
Cross-protocol test: a message sent over HTTP (REST) must reach a phone
that is connected over WebSocket, live and exactly once.

Runs the real app in-process with a temporary database, so no server
needs to be started by hand.
"""

import pytest
from fastapi.testclient import TestClient

import server.db as db
from server.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test_chatroom.db")

    # "with" runs the app's startup (init_db) and keeps one event loop alive,
    # which the WebSocket and the REST call need to share.
    with TestClient(app) as test_client:
        yield test_client


def register(client, username):
    data = client.post(
        "/api/register",
        json={"username": username, "password": "password123"}
    ).json()

    return data["access_token"], {"Authorization": f"Bearer {data['access_token']}"}


def test_rest_message_reaches_websocket_client_once(client):
    _, alice_headers = register(client, "alice")
    bob_token, _ = register(client, "bob")

    room_id = client.get(
        "/api/rooms", headers=alice_headers
    ).json()["rooms"][0]["room_id"]

    with client.websocket_connect(f"/ws/{room_id}?token={bob_token}") as bob_ws:

        def send(client_id, text):
            return client.post(
                "/api/messages",
                headers=alice_headers,
                json={"client_id": client_id, "room_id": room_id, "content": text}
            )

        send("x-1", "first over HTTP")

        frame = bob_ws.receive_json()

        assert frame["type"] == "message"
        assert frame["content"] == "first over HTTP"
        assert frame["sender"] == "alice"

        # A retry of the SAME message must not be pushed a second time.
        assert send("x-1", "first over HTTP").json()["created"] is False

        send("x-2", "second over HTTP")

        # If the retry had been broadcast, this would be "first over HTTP".
        assert bob_ws.receive_json()["content"] == "second over HTTP"