"""examples/check_cell.py, a team's check of its cell, against the fake gateway (no ROS)."""

import sys
from pathlib import Path

import pytest

pytest.importorskip("zmq")

from cell_api.protocol import reply  # noqa: E402

from conftest import TOKEN  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
import check_cell  # noqa: E402

MOVES_NOTHING = {"capabilities", "state", "gripper_state", "image", "record_status", "jog_status"}
# a 1 x 1 JPEG's first bytes are enough for its size; this header says 8 wide, 6 high
JPEG = bytes.fromhex("ffd8" "ffe000104a46494600010100000100010000" "ffc0000b080006000801011100") + b"\0" * 2048


@pytest.fixture
def cell(gateway):
    """A cell with everything answering: a ready robot, a gripper, two cameras, the recording, jogging off."""
    caps = {"robot": "fake", "joint_names": ["j1", "j2"], "commands": ["move_j", "stop", "servo"]}
    gateway.replies["capabilities"] = (0.0, [reply(caps)])
    gateway.replies["state"] = (0.0, [reply({"position": [0.0, 0.0], "mode": "ready", "age_s": 0.01})])
    gateway.replies["gripper_state"] = (0.0, [reply({"width": 0.085, "busy": False})])
    gateway.replies["image"] = (0.0, [reply({"camera": "cam1", "width": 8, "height": 6}), JPEG])
    status = {
        "recorder": {"recording": False, "episode": None, "free_gb": 103.9},
        "uploads": {"queue": 0, "error": None, "blocked": []},
    }
    gateway.replies["record_status"] = (0.0, [reply(status)])
    jog = {"on": False, "why": "no device plugged in", "device": None, "warnings": ["no workspace box"]}
    gateway.replies["jog_status"] = (0.0, [reply(jog)])
    return gateway


def run(gateway, *more: str) -> int:
    return check_cell.main(["--host", "127.0.0.1", "--token", TOKEN, "--port", str(gateway.port), *more])


def test_a_ready_cell_says_so_part_by_part_and_nothing_moves(cell, capsys):
    assert run(cell) == 0
    out = capsys.readouterr().out
    for line in (
        "ok  robot: fake, 2 joints (j1, j2)",
        "ok  mode: ready",
        "ok  commands: move_j, stop, servo",
        "ok  gripper: 85 mm wide, idle",
        "ok  cam1: 8x6, 2 kB",
        "ok  cam2: 8x6, 2 kB",
        "ok  recording: ready, 104 GB free on the cell; 0 episode(s) waiting for upload",
        "--  jogging: off (no device plugged in)",
        "careful: no workspace box",
        "the cell is ready: first_steps.py next",
    ):
        assert line in out
    assert "ok  network: a call takes" in out
    assert {command for _, command, _ in cell.requests} == MOVES_NOTHING


def test_what_isnt_ready_says_what_to_do_and_what_to_tell_the_organisers(cell, capsys):
    cell.replies["state"] = (0.0, [reply({"position": [0.0, 0.0], "mode": "protective_stop"})])
    cell.replies["image"] = (0.0, [reply(error="image: no answer from cam1's camera node: is it started?")])
    cell.replies["gripper_state"] = (0.0, [reply(error="no gripper state yet")])
    cell.replies["record_status"] = (0.0, [reply(error="this cell doesn't record")])
    assert run(cell, "--cameras", "cam1") == 0
    out = capsys.readouterr().out
    assert "!!  mode: protective_stop: cell.recover()" in out
    assert "!!  cam1: image: no answer from cam1's camera node: is it started? (or this cell has no cam1)" in out
    assert "--  gripper: none answers (no gripper state yet)" in out
    assert "--  recording: not on this cell (this cell doesn't record)" in out
    assert "not answering: cam1: tell the organisers" in out
    assert "the arm won't move as it is (protective_stop): its mode line above says what to do" in out
    assert "the cell is ready" not in out


def test_a_wrong_token_ends_at_once(cell, capsys):
    cell.replies["capabilities"] = (0.0, [reply(error="wrong token: each cell answers its own team's token only")])
    assert run(cell) == 1
    assert "the cell didn't answer as expected: wrong token" in capsys.readouterr().out
    assert [command for _, command, _ in cell.requests] == ["capabilities"]


def test_an_address_that_isnt_one_says_what_to_check(capsys):
    assert check_cell.main(["--host", "<the cell's address>", "--token", TOKEN]) == 1
    out = capsys.readouterr().out
    assert "isn't an address a cell can be reached at" in out and "the address as the organisers gave it?" in out


def test_save_keeps_each_cameras_image(cell, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert run(cell, "--cameras", "cam1", "--save") == 0
    assert (tmp_path / "cam1.jpg").read_bytes() == JPEG
    assert "saved as cam1.jpg" in capsys.readouterr().out


def test_stuck_uploads_are_for_the_organisers(cell, capsys):
    status = {"recorder": {"recording": False}, "uploads": {"queue": 3, "error": "the store refused", "blocked": []}}
    cell.replies["record_status"] = (0.0, [reply(status)])
    assert run(cell) == 0
    out = capsys.readouterr().out
    assert "!!  recording: ready; 3 episode(s) waiting for upload; uploads stuck: the store refused" in out
    assert "not answering: the uploads" in out
    assert "the arm is ready meanwhile: first_steps.py works without them" in out  # the team isn't held up


def test_a_jpegs_size_is_read_from_its_frame_header():
    assert check_cell.jpeg_size(JPEG) == (8, 6)
    assert check_cell.jpeg_size(b"not a JPEG") is None
    cv2 = pytest.importorskip("cv2")
    np = pytest.importorskip("numpy")
    real = cv2.imencode(".jpg", np.zeros((48, 64, 3), np.uint8))[1].tobytes()
    assert check_cell.jpeg_size(real) == (64, 48)
