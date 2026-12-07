"""examples/servo_wave.py, the servo from a laptop, against the fake gateway (no ROS)."""

import math
import sys
from pathlib import Path

import pytest

pytest.importorskip("zmq")

from cell_api.protocol import reply  # noqa: E402

from conftest import TOKEN  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
import servo_wave  # noqa: E402


def state(position: list[float]) -> tuple:
    return (0.0, [reply({"position": position, "mode": "ready", "age_s": 0.01})])


def test_the_wave_starts_from_where_the_arm_is_once_the_servo_runs(
    gateway, monkeypatch
):
    """The arm moved by hand while the program waited for "go": the wave is around the arm's pose then, never
    pulling it back to the pose read before (the final review's M8)."""
    gateway.replies["capabilities"] = (
        0.0,
        [
            reply(
                {
                    "robot": "fake",
                    "joint_names": ["j1", "j2"],
                    "commands": ["servo", "stop"],
                    "servo_rate_hz": 125.0,
                }
            )
        ],
    )
    gateway.replies["state"] = [
        state([0.0, 0.0]),
        state([0.3, 0.5]),
    ]  # moved during the prompt
    gateway.replies["servo_start"] = (
        0.0,
        [reply("servoing: the arm holds where it is")],
    )
    gateway.replies["servo"] = (0.0, [reply("batch of 20 points, to 1.00 s ahead")])
    gateway.replies["servo_stop"] = (
        0.0,
        [reply("servo ended (servo_stop()): 30 periods")],
    )
    monkeypatch.setattr("builtins.input", lambda _: "go")
    monkeypatch.setattr(
        servo_wave, "SPACING_S", 0.001
    )  # the last batch's play-out, short in the test
    argv = [
        "--host",
        "127.0.0.1",
        "--token",
        TOKEN,
        "--port",
        str(gateway.port),
        "--joint",
        "2",
    ]
    argv += ["--period-s", "2", "--seconds", "0.1"]
    assert servo_wave.main(argv) == 0
    commands = [command for _, command, _ in gateway.requests]
    assert commands.index("servo_start") < len(commands) - 1 - commands[::-1].index(
        "state"
    )
    batches = [
        args["positions"] for _, command, args in gateway.requests if command == "servo"
    ]
    assert batches
    for positions in batches:
        for q in positions:
            assert q[0] == 0.3  # the other joint stays where the arm is now
            assert (
                abs(q[1] - 0.5) <= math.radians(10) + 1e-12
            )  # the wave around the arm's pose now
    assert commands[-1] == "servo_stop"


def test_an_old_client_gets_a_clear_message_and_nothing_is_sent(gateway, monkeypatch, capsys):
    """A laptop with a client from before the servo: the example says what to install, never a traceback."""
    monkeypatch.delattr(servo_wave.Cell, "servo_start")
    argv = ["--host", "127.0.0.1", "--token", TOKEN, "--port", str(gateway.port)]
    assert servo_wave.main(argv) == 1
    assert "needs cell-api 0.2.0 or later" in capsys.readouterr().out
    assert gateway.requests == []
