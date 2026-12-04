"""cell_api's tests: a fake gateway, a ZeroMQ ROUTER in a thread answering canned replies (no ROS)."""

import threading
import time

import pytest

zmq = pytest.importorskip("zmq")

from cell_api.protocol import parse_request  # noqa: E402

TOKEN = "the-teams-token"  # noqa: S105 (a test value)


class FakeGateway:
    """Answers each command with replies[command]: (delay_s, frames), sent after delay_s, or a list of them used in
    turn (the last one kept); a command without one is never answered. Every request it got: (token, command, args).
    On port (the cell coming back on its address), else a free one."""

    def __init__(self, port: int | None = None):
        self.sock = zmq.Context.instance().socket(zmq.ROUTER)
        self.sock.setsockopt(zmq.LINGER, 0)
        if port is None:
            self.port = self.sock.bind_to_random_port("tcp://127.0.0.1")
        else:
            self.sock.bind(f"tcp://127.0.0.1:{port}")
            self.port = port
        self.replies: dict[str, tuple | list] = {}
        self.requests: list[tuple] = []
        self.running = True
        self.thread = threading.Thread(target=self._serve, daemon=True)
        self.thread.start()

    def _answer(self, command: str):
        answer = self.replies.get(command)
        if isinstance(answer, list):
            return answer.pop(0) if len(answer) > 1 else answer[0]
        return answer

    def _serve(self):
        due: list[tuple[float, list[bytes]]] = []  # (when, the frames to send)
        while self.running:
            if self.sock.poll(10):
                frames = self.sock.recv_multipart()  # a REQ's [identity, b"", request]
                envelope, (token, command, args) = frames[:2], parse_request(frames[2])
                self.requests.append((token, command, args))
                answer = self._answer(command)
                if answer is not None:
                    delay, out = answer
                    due.append((time.monotonic() + delay, envelope + out))
            now = time.monotonic()
            for item in [d for d in due if d[0] <= now]:
                due.remove(item)
                self.sock.send_multipart(item[1])
        self.sock.close()

    def close(self):
        self.running = False
        self.thread.join(timeout=2.0)


@pytest.fixture
def gateway():
    g = FakeGateway()
    yield g
    g.close()
