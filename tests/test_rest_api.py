
import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from server.rest_api import router
from server.db import init_db


# Create a separate FastAPI application for testing.
app = FastAPI()

app.include_router(router)

client = TestClient(app)


# Initialize the database before running tests.
@pytest.fixture(autouse=True)
def setup_database(tmp_path, monkeypatch):

    import server.db as db

    # Use a temporary database for every test.
    monkeypatch.setattr(
        db,
        "DB_PATH",
        tmp_path / "test_chatroom.db"
    )

    init_db()


# ==========================================
# 1. TEST REGISTRATION
# ==========================================

def test_register_user():

    response = client.post(
        "/api/register",
        json={
            "username": "rawan123",
            "password": "password123"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["message"] == "Registration successful."
    assert data["user"]["username"] == "rawan123"
    assert "access_token" in data


# ==========================================
# 2. TEST DUPLICATE REGISTRATION
# ==========================================

def test_duplicate_registration():

    client.post(
        "/api/register",
        json={
            "username": "rawan123",
            "password": "password123"
        }
    )

    response = client.post(
        "/api/register",
        json={
            "username": "rawan123",
            "password": "different123"
        }
    )

    assert response.status_code == 409


# ==========================================
# 3. TEST LOGIN
# ==========================================

def test_login():

    client.post(
        "/api/register",
        json={
            "username": "rawan123",
            "password": "password123"
        }
    )

    response = client.post(
        "/api/login",
        json={
            "username": "rawan123",
            "password": "password123"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["message"] == "Login successful."
    assert "access_token" in data


# ==========================================
# 4. TEST WRONG PASSWORD
# ==========================================

def test_wrong_password():

    client.post(
        "/api/register",
        json={
            "username": "rawan123",
            "password": "password123"
        }
    )

    response = client.post(
        "/api/login",
        json={
            "username": "rawan123",
            "password": "wrongpassword"
        }
    )

    assert response.status_code == 401


# ==========================================
# 5. TEST PROTECTED ROUTE
# ==========================================

def test_rooms_without_token():

    response = client.get("/api/rooms")

    assert response.status_code == 401


# ==========================================
# 6. TEST GET ROOMS
# ==========================================

def test_get_rooms():

    registration = client.post(
        "/api/register",
        json={
            "username": "rawan123",
            "password": "password123"
        }
    )

    token = registration.json()["access_token"]

    response = client.get(
        "/api/rooms",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200

    rooms = response.json()["rooms"]

    assert len(rooms) >= 1
    assert any(room["room_name"] == "general" for room in rooms)


# ==========================================
# 7. TEST SEND MESSAGE
# ==========================================

def test_send_message():

    registration = client.post(
        "/api/register",
        json={
            "username": "rawan123",
            "password": "password123"
        }
    )

    token = registration.json()["access_token"]

    # Get the general room ID.
    rooms = client.get(
        "/api/rooms",
        headers={
            "Authorization": f"Bearer {token}"
        }
    ).json()["rooms"]

    room_id = rooms[0]["room_id"]

    response = client.post(
        "/api/messages",
        headers={
            "Authorization": f"Bearer {token}"
        },
        json={
            "client_id": "message-001",
            "room_id": room_id,
            "content": "Hello everyone!"
        }
    )

    assert response.status_code == 201
    assert response.json()["message"]["content"] == "Hello everyone!"


# ==========================================
# 8. TEST GET MESSAGE HISTORY
# ==========================================

def test_get_message_history():

    registration = client.post(
        "/api/register",
        json={
            "username": "rawan123",
            "password": "password123"
        }
    )

    token = registration.json()["access_token"]

    headers = {
        "Authorization": f"Bearer {token}"
    }

    rooms = client.get(
        "/api/rooms",
        headers=headers
    ).json()["rooms"]

    room_id = rooms[0]["room_id"]

    # Send a message first.
    client.post(
        "/api/messages",
        headers=headers,
        json={
            "client_id": "message-002",
            "room_id": room_id,
            "content": "Testing history!"
        }
    )

    # Retrieve message history.
    response = client.get(
        "/api/messages",
        params={
            "room_id": room_id,
            "last_seen": 0
        },
        headers=headers
    )

    assert response.status_code == 200

    messages = response.json()["messages"]

    assert len(messages) == 1
    assert messages[0]["content"] == "Testing history!"
# ==========================================
# 9. TEST USERS, 1:1 CHATS, GROUPS AND MESSAGE SHAPE
# ==========================================

def make_user(username):
    """Register a user and return (auth headers, user_id)."""

    response = client.post(
        "/api/register",
        json={"username": username, "password": "password123"}
    )

    data = response.json()

    return (
        {"Authorization": f"Bearer {data['access_token']}"},
        data["user"]["user_id"]
    )


def test_username_with_colon_is_rejected():

    response = client.post(
        "/api/register",
        json={"username": "bad:name", "password": "password123"}
    )

    assert response.status_code == 400


def test_list_users_requires_token_and_hides_hashes():

    assert client.get("/api/users").status_code == 401

    headers, _ = make_user("alice")
    make_user("bob")

    response = client.get("/api/users", headers=headers)

    assert response.status_code == 200

    users = response.json()["users"]

    assert [u["username"] for u in users] == ["alice", "bob"]
    assert all("password_hash" not in u for u in users)


def test_dm_is_the_same_room_from_both_sides():

    alice, _ = make_user("Alice")
    bob, _ = make_user("bob")

    first = client.post("/api/dm", headers=alice, json={"username": "bob"})
    again = client.post("/api/dm", headers=alice, json={"username": "bob"})
    reverse = client.post("/api/dm", headers=bob, json={"username": "alice"})

    assert first.status_code == 200
    assert first.json()["room"]["room_name"] == "dm:alice:bob"

    room_id = first.json()["room"]["room_id"]

    assert again.json()["room"]["room_id"] == room_id
    assert reverse.json()["room"]["room_id"] == room_id


def test_dm_members_can_chat_and_outsiders_cannot():

    alice, _ = make_user("alice")
    bob, _ = make_user("bob")
    carol, _ = make_user("carol")

    room_id = client.post(
        "/api/dm", headers=alice, json={"username": "bob"}
    ).json()["room"]["room_id"]

    sent = client.post(
        "/api/messages",
        headers=alice,
        json={"client_id": "dm-1", "room_id": room_id, "content": "hi bob"}
    )

    assert sent.status_code == 201

    # Bob sees it in his own history.
    bob_view = client.get(
        "/api/messages", params={"room_id": room_id}, headers=bob
    )

    assert [m["content"] for m in bob_view.json()["messages"]] == ["hi bob"]

    # Carol is not a member: she can neither read nor write.
    assert client.get(
        "/api/messages", params={"room_id": room_id}, headers=carol
    ).status_code == 403

    assert client.post(
        "/api/messages",
        headers=carol,
        json={"client_id": "dm-2", "room_id": room_id, "content": "hey"}
    ).status_code == 403

    # And the DM never shows up in carol's room list.
    carol_rooms = client.get("/api/rooms", headers=carol).json()["rooms"]

    assert all(r["room_id"] != room_id for r in carol_rooms)


def test_dm_errors():

    alice, _ = make_user("alice")

    assert client.post(
        "/api/dm", headers=alice, json={"username": "ghost"}
    ).status_code == 404

    assert client.post(
        "/api/dm", headers=alice, json={"username": "alice"}
    ).status_code == 400


def test_create_group():

    alice, _ = make_user("alice")
    bob, _ = make_user("bob")
    carol, _ = make_user("carol")
    dave, _ = make_user("dave")

    response = client.post(
        "/api/rooms",
        headers=alice,
        json={"room_name": "Study group", "members": ["bob", "CAROL"]}
    )

    assert response.status_code == 201

    room_id = response.json()["room"]["room_id"]

    # Every member sees it, the outsider does not.
    for headers in (alice, bob, carol):
        rooms = client.get("/api/rooms", headers=headers).json()["rooms"]
        assert any(r["room_id"] == room_id for r in rooms)

    dave_rooms = client.get("/api/rooms", headers=dave).json()["rooms"]
    assert all(r["room_id"] != room_id for r in dave_rooms)


def test_group_rejects_bad_requests():

    alice, _ = make_user("alice")
    make_user("bob")
    make_user("carol")

    def create(name, members):
        return client.post(
            "/api/rooms",
            headers=alice,
            json={"room_name": name, "members": members}
        )

    assert create("Team", ["bob", "carol"]).status_code == 201

    # Name already taken (case-insensitive).
    assert create("team", ["bob", "carol"]).status_code == 409

    # "dm:" is reserved for 1:1 chats.
    assert create("dm:evil", ["bob", "carol"]).status_code == 400

    # Too few members (creator + 1, or duplicates that collapse).
    assert create("Tiny", ["bob"]).status_code == 400
    assert create("Tiny", ["bob", "BOB"]).status_code == 400

    # Unknown member: nothing is created.
    assert create("Ghosts", ["bob", "ghost"]).status_code == 404

    rooms = client.get("/api/rooms", headers=alice).json()["rooms"]

    assert "Ghosts" not in [r["room_name"] for r in rooms]


def test_group_messages_stay_in_the_group():

    alice, _ = make_user("alice")
    bob, _ = make_user("bob")
    make_user("carol")

    group_id = client.post(
        "/api/rooms",
        headers=alice,
        json={"room_name": "Trio", "members": ["bob", "carol"]}
    ).json()["room"]["room_id"]

    dm_id = client.post(
        "/api/dm", headers=alice, json={"username": "bob"}
    ).json()["room"]["room_id"]

    client.post(
        "/api/messages",
        headers=alice,
        json={"client_id": "g-1", "room_id": group_id, "content": "to group"}
    )

    group = client.get(
        "/api/messages", params={"room_id": group_id}, headers=bob
    ).json()["messages"]

    dm = client.get(
        "/api/messages", params={"room_id": dm_id}, headers=bob
    ).json()["messages"]

    assert [m["content"] for m in group] == ["to group"]
    assert dm == []


def test_sent_message_includes_sender_and_retry_is_not_duplicated():

    headers, _ = make_user("alice")

    room_id = client.get(
        "/api/rooms", headers=headers
    ).json()["rooms"][0]["room_id"]

    body = {"client_id": "retry-1", "room_id": room_id, "content": "once"}

    first = client.post("/api/messages", headers=headers, json=body)
    retry = client.post("/api/messages", headers=headers, json=body)

    assert first.json()["created"] is True
    assert first.json()["message"]["sender"] == "alice"

    # Same client_id again: accepted, but stored only once.
    assert retry.json()["created"] is False
    assert retry.json()["message"]["id"] == first.json()["message"]["id"]
    assert retry.json()["message"]["sender"] == "alice"

    history = client.get(
        "/api/messages", params={"room_id": room_id}, headers=headers
    ).json()["messages"]

    assert len(history) == 1


def test_special_characters_survive_unchanged():

    headers, _ = make_user("alice")

    room_id = client.get(
        "/api/rooms", headers=headers
    ).json()["rooms"][0]["room_id"]

    # Arabic, quotes, braces, pipe, backslash, a literal \n and \t typed
    # as characters, and a real multi-line message.
    text = 'مرحبا "hi" {x} | \\ \\n \\t\nsecond line'

    client.post(
        "/api/messages",
        headers=headers,
        json={"client_id": "special-1", "room_id": room_id, "content": text}
    )

    stored = client.get(
        "/api/messages", params={"room_id": room_id}, headers=headers
    ).json()["messages"]

    assert stored[0]["content"] == text


def test_message_is_stored_exactly_as_typed_including_edge_whitespace():

    headers, _ = make_user("alice")

    room_id = client.get(
        "/api/rooms", headers=headers
    ).json()["rooms"][0]["room_id"]

    text = "  indented\nand a trailing newline\n"

    client.post(
        "/api/messages",
        headers=headers,
        json={"client_id": "ws-1", "room_id": room_id, "content": text}
    )

    stored = client.get(
        "/api/messages", params={"room_id": room_id}, headers=headers
    ).json()["messages"]

    # REST must not trim the text: the WebSocket path stores it untouched.
    assert stored[0]["content"] == text