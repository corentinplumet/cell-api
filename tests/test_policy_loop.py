"""examples/policy_loop.py, a policy's loop from a laptop, against the fake gateway (no ROS)."""

import math
import sys
import time
from pathlib import Path

import pytest

pytest.importorskip("zmq")

from cell_api import Cell  # noqa: E402
from cell_api.protocol import reply  # noqa: E402

from conftest import TOKEN  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
import policy_loop  # noqa: E402

CAPS = {
    "robot": "fake",
    "joint_names": ["j1", "j2"],
    "joint_min": [-3.0, -3.0],
    "joint_max": [3.0, 0.55],
    "commands": ["servo", "stop"],
    "servo_rate_hz": 125.0,
}
HOLD = [policy_loop.HOLD_S]  # the first batch's times: the arm held where it is


def state(position: list[float]) -> tuple:
    sample = {
        "position": position,
        "velocity": [0.0, 0.0],
        "tcp_pose": [0.3, 0.0, 0.2, 0.0, 1.0, 0.0, 0.0],
        "stamp": 1.0,
        "mode": "ready",
        "age_s": 0.01,
    }
    return (0.0, [reply(sample)])


@pytest.fixture
def cell(gateway, monkeypatch):
    """A cell with a servo and no gripper, the arm at [0.3, 0.5]; "go" typed at the prompt."""
    gateway.replies["capabilities"] = (0.0, [reply(CAPS)])
    gateway.replies["state"] = state([0.3, 0.5])
    gateway.replies["gripper_state"] = (0.0, [reply(error="no gripper state yet")])
    gateway.replies["servo_start"] = (0.0, [reply("servoing: the arm holds where it is")])
    gateway.replies["servo"] = (0.0, [reply("batch taken")])
    gateway.replies["servo_stop"] = (0.0, [reply("servo ended (servo_stop())")])
    monkeypatch.setattr("builtins.input", lambda _: "go")
    return gateway


def client(gateway) -> Cell:
    return Cell("127.0.0.1", TOKEN, port=gateway.port, timeout_s=5.0)


def commands(gateway) -> list[str]:
    return [command for _, command, _ in gateway.requests]


def batches(gateway) -> list[dict]:
    """The servo batches after the first, which only holds the arm."""
    sent = [args for _, command, args in gateway.requests if command == "servo"]
    assert sent[0] == {"times": HOLD, "positions": [[0.3, 0.5]]}
    return sent[1:]


def far(observation: dict, task: str):
    """A policy asking for every joint 1 rad further, 4 targets."""
    return [[q + 1.0 for q in observation["position"]]] * 4, None


def test_the_stand_in_waves_one_joint_around_where_the_arm_is_once_the_servo_runs(cell):
    """The arm moved while the program waited for "go": the wave is around its pose then, as servo_wave.py's."""
    cell.replies["state"] = [state([0.0, 0.0]), state([0.3, 0.5])]  # moved during the prompt
    argv = ["--host", "127.0.0.1", "--token", TOKEN, "--port", str(cell.port), "--joint", "2"]
    assert policy_loop.main([*argv, "--period-s", "2", "--seconds", "0.3", "--every-s", "0.05"]) == 0
    sent = commands(cell)
    assert sent.index("servo_start") < sent.index("servo") and sent[-1] == "servo_stop"
    waves = batches(cell)
    assert waves
    for wave in waves:
        assert wave["times"] == sorted(wave["times"]) and wave["times"][0] >= policy_loop.AHEAD_MIN_S
        assert wave["times"][-1] <= policy_loop.STEPS * policy_loop.STEP_S
        for q in wave["positions"]:
            assert q[0] == 0.3  # the other joint stays where the arm is now
            assert abs(q[1] - 0.5) <= math.radians(5) + 1e-12  # the wave around the arm's pose now


def test_late_targets_are_dropped_and_the_rest_timed_from_now():
    """Targets due 0.1, 0.2, 0.3 and 0.4 s after the observation, sent 0.25 s after it: two are in the past."""
    targets = [[0.0], [0.1], [0.2], [0.3]]
    times, positions, late, held = policy_loop.batch(targets, 0.1, 0.25, [-1.0], [1.0])
    assert times == pytest.approx([0.05, 0.15]) and positions == [[0.2], [0.3]]
    assert (late, held) == (2, 0)
    # one due in less than the batch's way to the cell is late too
    assert policy_loop.batch(targets, 0.1, 0.09, [-1.0], [1.0])[2] == 1
    assert policy_loop.batch(targets, 0.1, 5.0, [-1.0], [1.0])[:3] == ([], [], 4)


def test_each_joint_is_held_inside_its_limits():
    times, positions, late, held = policy_loop.batch([[2.0, 0.0], [-2.0, 0.1]], 0.1, 0.0, [-0.5, -0.5], [0.5, 0.5])
    assert positions == [[0.5, 0.0], [-0.5, 0.1]] and (late, held) == (0, 2)


def test_targets_stay_near_where_the_arm_started_and_inside_the_joint_ranges(cell, capsys):
    """max_delta 0.1 rad around [0.3, 0.5], j2's range ending at 0.55: a policy asking 1 rad further gets
    [0.4, 0.55]."""
    assert policy_loop.run(client(cell), CAPS, far, seconds=0.2, every_s=0.05, step_s=0.1, max_delta=0.1) == 0
    sent = batches(cell)
    assert sent
    for one in sent:
        assert all(q == pytest.approx([0.4, 0.55]) for q in one["positions"])
    assert "held inside the limits" in capsys.readouterr().out


def test_the_gripper_moves_in_its_own_thread_while_the_batches_go_on(cell):
    """A grip that takes 0.3 s to answer: the servo's batches aren't kept waiting, and the same width isn't asked
    twice."""
    cell.replies["gripper_state"] = (0.0, [reply({"width": 0.05, "busy": False, "grip_detected": False})])
    cell.replies["gripper_move"] = (0.3, [reply({"width": 0.02, "holding": True, "reached_goal": False})])
    seen = []

    def grips(observation, task):
        seen.append(observation["gripper_width"])
        return [list(observation["position"])] * 4, 0.02

    assert policy_loop.run(client(cell), CAPS, grips, seconds=0.5, every_s=0.05, step_s=0.1) == 0
    moves = [args for _, command, args in cell.requests if command == "gripper_move"]
    assert moves == [{"width": 0.02, "force": 20.0}]
    asked = commands(cell).index("gripper_move")
    assert commands(cell)[asked:].count("servo") >= 3  # sent while the grip was still running
    assert set(seen) == {0.05}


def test_a_new_width_moves_the_gripper_again(cell):
    cell.replies["gripper_state"] = (0.0, [reply({"width": 0.05, "busy": False, "grip_detected": False})])
    cell.replies["gripper_move"] = (0.0, [reply({"width": 0.02, "holding": False, "reached_goal": True})])
    turn = iter(range(1000))

    def opens_later(observation, task):
        return [list(observation["position"])] * 4, 0.02 if next(turn) < 4 else 0.06

    assert policy_loop.run(client(cell), CAPS, opens_later, seconds=0.5, every_s=0.05, step_s=0.1) == 0
    widths = [args["width"] for _, command, args in cell.requests if command == "gripper_move"]
    assert widths == [0.02, 0.06]


def test_a_policy_slower_than_its_targets_is_refused_before_anything_moves(cell, capsys):
    def slow(observation, task):
        time.sleep(0.05)
        return [list(observation["position"])] * 2, None  # 2 targets 0.01 s apart: 0.02 s

    assert policy_loop.run(client(cell), CAPS, slow, step_s=0.01) == 1
    assert "every one would be late" in capsys.readouterr().out
    assert "servo_start" not in commands(cell)


def test_a_turn_whose_targets_are_all_late_sends_nothing(cell, capsys):
    """Quick when asked before the start, slow after: the turn says so, and only the holding batch was sent."""
    turn = iter(range(1000))

    def slows_down(observation, task):
        if next(turn):
            time.sleep(0.15)
        return [list(observation["position"])] * 2, None  # 2 targets 0.05 s apart: 0.1 s

    assert policy_loop.run(client(cell), CAPS, slows_down, seconds=0.2, every_s=0.05, step_s=0.05) == 0
    assert batches(cell) == []
    assert "every target was late, nothing sent" in capsys.readouterr().out


def test_targets_of_another_size_are_refused_before_anything_moves(cell, capsys):
    assert policy_loop.run(client(cell), CAPS, lambda observation, task: ([[0.0, 0.0, 0.0]], None)) == 2
    assert "each of 2 joints (j1, j2)" in capsys.readouterr().out
    assert "servo_start" not in commands(cell)


def test_the_images_reach_the_policy_as_arrays(cell, capsys):
    np = pytest.importorskip("numpy")
    cv2 = pytest.importorskip("cv2")
    jpeg = cv2.imencode(".jpg", np.zeros((2, 4, 3), np.uint8))[1].tobytes()
    meta = {"camera": "cam1", "width": 4, "height": 2, "stamp": 1.0}
    cell.replies["image"] = (0.0, [reply(meta), jpeg])
    shapes = set()

    def looks(observation, task):
        shapes.add(observation["images"]["cam1"].shape)
        return [list(observation["position"])] * 4, None

    args = {"task": "pick", "cameras": ["cam1"], "seconds": 0.1, "step_s": 0.1}
    assert policy_loop.run(client(cell), CAPS, looks, image_size=None, **args) == 0  # as the cell gives them
    assert shapes == {(2, 4, 3)}
    assert "(cam1 4x2)" in capsys.readouterr().out
    assert (TOKEN, "image", {"camera": "cam1"}) in cell.requests


def test_the_images_are_brought_to_the_datasets_size_as_the_cell_records_them(cell, capsys):
    """The camera's own frame is larger than the dataset's: the policy gets it cut to the dataset's shape and shrunk,
    and the start says both sizes."""
    np = pytest.importorskip("numpy")
    cv2 = pytest.importorskip("cv2")
    jpeg = cv2.imencode(".jpg", np.zeros((48, 128, 3), np.uint8))[1].tobytes()  # 128 wide, 48 high
    cell.replies["image"] = (0.0, [reply({"camera": "cam1", "width": 128, "height": 48}), jpeg])
    shapes = set()

    def looks(observation, task):
        shapes.add(observation["images"]["cam1"].shape)
        return [list(observation["position"])] * 4, None

    args = {"cameras": ["cam1"], "seconds": 0.1, "step_s": 0.1, "image_size": (32, 24)}
    assert policy_loop.run(client(cell), CAPS, looks, **args) == 0
    assert shapes == {(24, 32, 3)}
    assert "(cam1 128x48 as 32x24)" in capsys.readouterr().out


def test_an_image_is_cut_to_the_datasets_shape_about_its_centre_then_shrunk():
    """As the cell's recording: the most of the view kept, the same on both sides."""
    np = pytest.importorskip("numpy")
    pytest.importorskip("cv2")
    columns = np.tile(np.arange(100, dtype=np.uint8), (50, 1))  # 100 wide, 50 high: each pixel its column's number
    wide = policy_loop.as_recorded(np.dstack([columns] * 3), 40, 30)  # 4:3 from 2:1: 67 columns kept, 16 .. 82
    assert wide.shape == (30, 40, 3)
    assert 16 <= wide[0, 0, 0] <= 18 and 81 <= wide[0, -1, 0] <= 82
    rows = np.tile(np.arange(100, dtype=np.uint8)[:, None], (1, 50))  # 50 wide, 100 high: each pixel its row's number
    tall = policy_loop.as_recorded(np.dstack([rows] * 3), 40, 30)  # 38 rows kept, 31 .. 68
    assert tall.shape == (30, 40, 3)
    assert 31 <= tall[0, 0, 0] <= 32 and 67 <= tall[-1, 0, 0] <= 68
    same = np.arange(480 * 640 * 3, dtype=np.uint8).reshape(480, 640, 3)
    assert np.array_equal(policy_loop.as_recorded(same, 640, 480), same)  # already the dataset's size: unchanged
    assert policy_loop.as_recorded(np.zeros((768, 1024, 3), np.uint8), 640, 480).shape == (480, 640, 3)


def test_anything_but_go_moves_nothing(cell, monkeypatch, capsys):
    monkeypatch.setattr("builtins.input", lambda _: "")
    argv = ["--host", "127.0.0.1", "--token", TOKEN, "--port", str(cell.port)]
    assert policy_loop.main([*argv, "--joint", "1"]) == 0
    assert "nothing moved" in capsys.readouterr().out
    assert not {"servo_start", "servo"} & set(commands(cell))


def test_a_robot_without_a_servo_is_told_so(cell, capsys):
    cell.replies["capabilities"] = (0.0, [reply({**CAPS, "commands": ["move_j", "stop"]})])
    argv = ["--host", "127.0.0.1", "--token", TOKEN, "--port", str(cell.port)]
    assert policy_loop.main(argv) == 1
    assert "has no servo" in capsys.readouterr().out
    assert commands(cell) == ["capabilities"]
