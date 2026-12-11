"""examples/first_steps.py, a team's first program, against the fake gateway (no ROS)."""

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
    gateway.replies["gripper_state"] = (0.0, [reply(error="no gripper node on this cell")])
    gateway.replies["image"] = (0.0, [reply(error="image: no answer from cam1's camera node")])
    monkeypatch.setattr("builtins.input", lambda _: "go")
    monkeypatch.chdir(tmp_path)
    argv = ["--host", "127.0.0.1", "--token", TOKEN, "--port", str(gateway.port), "--joint", "1"]
    assert first_steps.main(argv) == 0
    moves = [args["joints"] for _, command, args in gateway.requests if command == "move_j"]
    assert moves == [[pytest.approx(math.radians(5.0)), 0.5], [0.0, 0.5]]


@pytest.fixture
def cell(gateway, monkeypatch, tmp_path):
    """A cell with two joints, a gripper and no camera, the arm at [0.2, 0.5]."""
    gateway.replies["capabilities"] = (
        0.0,
        [reply({"robot": "fake", "joint_names": ["j1", "j2"], "commands": ["move_j", "stop"]})],
    )
    gateway.replies["state"] = state([0.2, 0.5])
    gateway.replies["move_j"] = (0.0, [reply("target reached")])
    gateway.replies["gripper_state"] = (0.0, [reply({"width": 0.085, "busy": False})])
    gateway.replies["gripper_open"] = (0.0, [reply("open: fully open")])
    gateway.replies["gripper_close"] = (0.0, [reply("close: closed")])
    gateway.replies["image"] = (0.0, [reply(error="image: no answer from cam1's camera node")])
    monkeypatch.chdir(tmp_path)
    return gateway


def run(gateway, monkeypatch, typed: list[str], *more: str) -> list[str]:
    """first_steps with these answers to its prompts: the commands the cell got."""
    answers = iter(typed)
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    argv = ["--host", "127.0.0.1", "--token", TOKEN, "--port", str(gateway.port), *more]
    assert first_steps.main(argv) == 0
    return [command for _, command, _ in gateway.requests]


def test_nothing_moves_without_its_go(cell, monkeypatch, capsys):
    """Enter at both prompts: neither the arm nor the gripper is told to move."""
    assert run(cell, monkeypatch, ["", ""]) == ["capabilities", "state", "gripper_state", "image"]
    out = capsys.readouterr().out
    assert "the gripper is 85 mm wide: it would open, then close (it lets go of what it holds)" in out


def test_the_gripper_moves_after_its_own_go_only(cell, monkeypatch):
    commands = run(cell, monkeypatch, ["", "go"])
    assert "move_j" not in commands
    assert commands[-3:] == ["gripper_open", "gripper_close", "image"]


def test_the_arms_go_doesnt_move_the_gripper(cell, monkeypatch):
    commands = run(cell, monkeypatch, ["go", "no"])
    assert commands.count("move_j") == 2 and not {"gripper_open", "gripper_close"} & set(commands)


def test_the_last_joint_moves_unless_another_is_named(cell, monkeypatch):
    """The wrist's last joint by default: the arm stays where it is, whatever its size."""
    run(cell, monkeypatch, ["go", ""])
    moves = [args["joints"] for _, command, args in cell.requests if command == "move_j"]
    assert moves == [[0.2, pytest.approx(0.5 + math.radians(5.0))], [0.2, 0.5]]


def test_a_cell_without_a_gripper_isnt_asked_about_it(cell, monkeypatch, capsys):
    cell.replies["gripper_state"] = (0.0, [reply(error="no gripper node on this cell")])
    assert run(cell, monkeypatch, [""]) == ["capabilities", "state", "gripper_state", "image"]  # one prompt only
    assert "gripper: no gripper node on this cell" in capsys.readouterr().out
