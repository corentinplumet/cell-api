"""examples/record_freedrive.py, a demonstration by hand, against the fake gateway (no ROS)."""

import sys
from pathlib import Path

import pytest

pytest.importorskip("zmq")

from cell_api.protocol import reply  # noqa: E402

from conftest import TOKEN  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
import record_freedrive  # noqa: E402

EPISODE = "UR3_1-20261207-150405"


@pytest.fixture
def cell(gateway):
    gateway.replies["freedrive"] = (0.0, [reply("freedrive")])
    gateway.replies["record_start"] = (0.0, [reply(EPISODE)])
    gateway.replies["record_stop"] = (0.0, [reply(f"{EPISODE}: 4.2 s, kept")])
    status = {
        "recorder": {"recording": False},
        "uploads": {"queue": 1, "uploading": EPISODE, "uploaded": [], "error": None},
    }
    gateway.replies["record_status"] = (0.0, [reply(status)])
    return gateway


def run(gateway, monkeypatch, typed: list[str]) -> int:
    answers = iter(typed)

    def typing(prompt=""):
        answer = next(answers)
        if isinstance(answer, BaseException):
            raise answer
        return answer

    monkeypatch.setattr("builtins.input", typing)
    argv = ["--host", "127.0.0.1", "--token", TOKEN, "--port", str(gateway.port)]
    return record_freedrive.main([*argv, "--task", "pick the red cube"])


def test_freedrive_is_on_before_the_recording_and_off_after(cell, monkeypatch, capsys):
    assert run(cell, monkeypatch, ["", ""]) == 0  # Enter: start; Enter: stop, kept
    assert cell.requests == [
        (TOKEN, "freedrive", {"on": True}),
        (TOKEN, "record_start", {"task": "pick the red cube"}),
        (TOKEN, "record_stop", {"keep": True}),
        (TOKEN, "freedrive", {"on": False}),
        (TOKEN, "record_status", {}),
    ]
    out = capsys.readouterr().out
    assert EPISODE in out and "1 episode(s) waiting" in out


def test_d_discards_the_demonstration(cell, monkeypatch):
    assert run(cell, monkeypatch, ["", "d"]) == 0
    assert (TOKEN, "record_stop", {"keep": False}) in cell.requests


def test_ctrl_c_while_recording_discards_and_turns_freedrive_off(cell, monkeypatch):
    assert run(cell, monkeypatch, ["", KeyboardInterrupt()]) == 1
    commands = [(c, a) for _, c, a in cell.requests]
    assert commands[-2:] == [("record_stop", {"keep": False}), ("freedrive", {"on": False})]


def test_a_refused_start_turns_freedrive_off(cell, monkeypatch, capsys):
    cell.replies["record_start"] = (0.0, [reply(error="cam2: 6 fps, its dataset rate 30")])
    assert run(cell, monkeypatch, [""]) == 1
    assert [c for _, c, _ in cell.requests] == ["freedrive", "record_start", "freedrive"]
    assert cell.requests[-1][2] == {"on": False}
    assert "cam2: 6 fps" in capsys.readouterr().out


def test_an_old_client_gets_a_clear_message_and_nothing_is_sent(gateway, monkeypatch, capsys):
    monkeypatch.delattr(record_freedrive.Cell, "record_start")
    assert run(gateway, monkeypatch, []) == 1
    assert "needs cell-api 0.3.0 or later" in capsys.readouterr().out
    assert gateway.requests == []
