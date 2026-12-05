
import asyncio
from server.manager import ConnectionManager


class FakeWebSocket:

    def __init__(self):
        self.accepted = False
        self.messages = []

    async def accept(self):
        self.accepted = True

    async def send_json(self, message):
        self.messages.append(message)


def test_connect():
    manager = ConnectionManager()
    client = FakeWebSocket()

    asyncio.run(manager.connect(client, 1))

    assert client.accepted
    assert manager.connection_count() == 1


def test_disconnect():
    manager = ConnectionManager()
    client = FakeWebSocket()

    asyncio.run(manager.connect(client, 1))
    manager.disconnect(client, 1)

    assert manager.connection_count() == 0


def test_multiple_connections():
    manager = ConnectionManager()
    client1 = FakeWebSocket()
    client2 = FakeWebSocket()

    asyncio.run(manager.connect(client1, 1))
    asyncio.run(manager.connect(client2, 1))

    assert manager.connection_count() == 2


def test_broadcast():
    manager = ConnectionManager()
    client1 = FakeWebSocket()
    client2 = FakeWebSocket()

    asyncio.run(manager.connect(client1, 1))
    asyncio.run(manager.connect(client2, 1))

    message = {"content": "Hello"}

    asyncio.run(manager.broadcast(1, message))

    assert client1.messages == [message]
    assert client2.messages == [message]


def test_room_isolation():
    manager = ConnectionManager()
    client1 = FakeWebSocket()
    client2 = FakeWebSocket()

    asyncio.run(manager.connect(client1, 1))
    asyncio.run(manager.connect(client2, 2))

    message = {"content": "Private message"}

    asyncio.run(manager.broadcast(1, message))

    assert client1.messages == [message]
    assert client2.messages == []
