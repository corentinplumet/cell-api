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


def test_ctrl_c_while_the_start_runs_discards_what_it_started(cell, monkeypatch, capsys):
    """Ctrl-C during record_start (the cameras switching: seconds): the cell may start it all the same. It is
    discarded, never left recording the arm idle up to the cell's limit."""
    started = record_freedrive.Cell.record_start

    def interrupted(self, task):
        started(self, task)  # the cell started it ...
        raise KeyboardInterrupt  # ... the person pressed Ctrl-C before the answer

    monkeypatch.setattr(record_freedrive.Cell, "record_start", interrupted)
    assert run(cell, monkeypatch, [""]) == 1
    commands = [(c, a) for _, c, a in cell.requests]
    assert commands[-2:] == [("record_stop", {"keep": False}), ("freedrive", {"on": False})]


def test_a_stop_the_cell_refuses_is_said_without_a_traceback(cell, monkeypatch, capsys):
    """The episode ended by itself meanwhile (the cell's limit), or the start never happened: the cell's reason."""
    cell.replies["record_stop"] = (0.0, [reply(error="not recording")])
    assert run(cell, monkeypatch, ["", KeyboardInterrupt()]) == 1
    assert "not recording" in capsys.readouterr().out
    assert cell.requests[-1][1:] == ("freedrive", {"on": False})
    assert run(cell, monkeypatch, ["", ""]) == 1  # Enter: stop and keep, refused
    assert cell.requests[-1][1:] == ("freedrive", {"on": False})


def test_an_episode_already_recording_can_be_discarded(cell, monkeypatch, capsys):
    """A recording left running (another program, an earlier run): said, and d then Enter discards it."""
    cell.replies["record_start"] = (
        0.0,
        [reply(error=f"already recording {EPISODE} (record_stop first)")],
    )
    assert run(cell, monkeypatch, ["", "d"]) == 1
    assert (TOKEN, "record_stop", {"keep": False}) in cell.requests
    assert cell.requests[-1][1:] == ("freedrive", {"on": False})
    assert f"already recording {EPISODE}" in capsys.readouterr().out


def test_keys_typed_while_the_start_runs_never_stop_the_episode(cell, monkeypatch, capsys):
    """The start takes a few seconds (the cameras switch): an Enter pressed again meanwhile is dropped before the
    stop's question, never read as "stop and keep" (a cell, 2026-12-07: an episode stopped 0.1 s after its start)."""
    events: list[str] = []
    monkeypatch.setattr(record_freedrive, "drop_typed_ahead", lambda: events.append("dropped"))
    started = record_freedrive.Cell.record_start
    monkeypatch.setattr(
        record_freedrive.Cell,
        "record_start",
        lambda self, task: events.append("record_start") or started(self, task),
    )
    answers = iter(["", ""])

    def typing(prompt=""):
        events.append("asked: " + prompt.split(";")[0].split(":")[0])
        return next(answers)

    monkeypatch.setattr("builtins.input", typing)
    argv = ["--host", "127.0.0.1", "--token", TOKEN, "--port", str(cell.port), "--task", "pick"]
    assert record_freedrive.main(argv) == 0
    assert events == ["asked: hold the arm", "record_start", "dropped", "asked: Enter"]
    out = capsys.readouterr().out
    assert out.index("starting") < out.index(f"recording {EPISODE}")


def test_an_old_client_gets_a_clear_message_and_nothing_is_sent(gateway, monkeypatch, capsys):
    monkeypatch.delattr(record_freedrive.Cell, "record_start")
    assert run(gateway, monkeypatch, []) == 1
    assert "needs cell-api 0.3.0 or later" in capsys.readouterr().out
    assert gateway.requests == []
