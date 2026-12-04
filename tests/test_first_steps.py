"""cell_api/examples/first_steps.py, a team's first program, against the fake gateway (no ROS)."""

import math
import sys
from pathlib import Path

import pytest

pytest.importorskip("zmq")

from cell_api.protocol import reply  # noqa: E402

from conftest import TOKEN  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
import first_steps  # noqa: E402


def state(position: list[float]) -> tuple:
    sample = {
        "position": position,
        "mode": "ready",
        "age_s": 0.01,
        "tcp_pose": [0.3, 0.0, 0.2, 0.0, 1.0, 0.0, 0.0],
    }
    return (0.0, [reply(sample)])


def test_the_move_starts_from_where_the_arm_is_after_go(gateway, monkeypatch, tmp_path):
    """The arm moved by hand while the program waited for "go": the joint moves from there, the others stay."""
    gateway.replies["capabilities"] = (
        0.0,
        [reply({"robot": "fake", "joint_names": ["j1", "j2"], "commands": ["move_j", "stop"]})],
    )
    gateway.replies["state"] = [state([0.0, 0.0]), state([0.0, 0.5])]  # j2 moved during the prompt
    gateway.replies["move_j"] = (0.0, [reply("target reached")])
    gateway.replies["gripper_open"] = (0.0, [reply(error="gripper_open: no gripper node")])
    gateway.replies["image"] = (0.0, [reply(error="image: no answer from cam1's camera node")])
    monkeypatch.setattr("builtins.input", lambda _: "go")
    monkeypatch.chdir(tmp_path)
    argv = ["--host", "127.0.0.1", "--token", TOKEN, "--port", str(gateway.port)]
    assert first_steps.main(argv) == 0
    moves = [args["joints"] for _, command, args in gateway.requests if command == "move_j"]
    assert moves == [[pytest.approx(math.radians(5.0)), 0.5], [0.0, 0.5]]
