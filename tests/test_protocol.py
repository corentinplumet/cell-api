"""cell_api.protocol: the wire format between the teams' client and the cell's gateway (no ROS, no network)."""

import json
import math

import pytest
from cell_api.protocol import (
    COMMANDS,
    PORT,
    CellError,
    ProtocolError,
    parse_reply,
    parse_request,
    reply,
    request,
)

POSE = [0.3, 0.0, 0.2, 0.0, 1.0, 0.0, 0.0]


def test_a_request_round_trips():
    data = request("tok", "move_j", joints=[0.0, -1.57, 1.2], speed=0.2)
    assert parse_request(data) == ("tok", "move_j", {"joints": [0.0, -1.57, 1.2], "speed": 0.2})
    assert parse_request(request("tok", "stop")) == ("tok", "stop", {})
    assert parse_request(request("tok", "move_c", via=POSE, pose=POSE))[2] == {
        "via": POSE,
        "pose": POSE,
    }
    assert parse_request(request("tok", "set_output", name="valve", value=True))[2] == {
        "name": "valve",
        "value": True,
    }


def test_missing_argument_is_named():
    with pytest.raises(ProtocolError, match="move_j needs joints"):
        parse_request(request("tok", "move_j"))
    with pytest.raises(ProtocolError, match="set_output needs name, value"):
        parse_request(request("tok", "set_output"))


def test_invalid_json_unknown_command_and_no_token_are_refused():
    for data, why in [
        (b"{not json", "invalid JSON"),
        (b"\xff\xfe", "invalid JSON"),
        (b"[1, 2]", "a JSON object"),
        (request("tok", "dance"), "unknown command 'dance'"),
        (json.dumps({"command": "stop", "args": {}}).encode(), "no token"),
        (json.dumps({"token": "", "command": "stop"}).encode(), "no token"),
        (json.dumps({"token": "tok", "command": "stop", "args": [1]}).encode(), "args"),
    ]:
        with pytest.raises(ProtocolError, match=why):
            parse_request(data)


def test_wrong_argument_types_and_unknown_arguments_are_refused():
    for args, why in [
        ({"joints": "home"}, "joints must be a list of numbers"),
        ({"joints": []}, "joints must be a list of numbers"),
        ({"joints": [0.1, True]}, "joints must be a list of numbers"),
        ({"joints": [0.1, math.nan]}, "joints must be finite"),
        ({"joints": [0.1], "velocity": 1.0}, "move_j doesn't take velocity"),
        ({"joints": [0.1], "speed": "fast"}, "speed must be a number, 0 or more"),
        ({"joints": [0.1], "speed": -0.1}, "speed must be a number, 0 or more"),
    ]:
        with pytest.raises(ProtocolError, match=why):
            parse_request(request("tok", "move_j", **args))
    with pytest.raises(ProtocolError, match=r"pose must be 7 numbers \[x, y, z, qx, qy, qz, qw\]"):
        parse_request(request("tok", "move_l", pose=[0.3, 0.0, 0.2]))
    with pytest.raises(ProtocolError, match="on must be true or false"):
        parse_request(request("tok", "enable", on=1))
    with pytest.raises(ProtocolError, match="camera must be a name"):
        parse_request(request("tok", "image", camera=3))


def test_an_error_reply_raises_cell_error_with_its_message():
    assert parse_reply(reply("target reached")) == "target reached"
    assert parse_reply(reply()) is None
    with pytest.raises(CellError, match="the UR has 6 joints"):
        parse_reply(reply(error="the UR has 6 joints"))
    with pytest.raises(CellError, match="not a reply from a cell's gateway"):
        parse_reply(b"garbage")


def test_nan_and_infinity_travel_as_they_are():
    """The contract's NaN (nothing measured) and a joint without limits (inf): never a filled-in value."""
    got = parse_reply(reply({"joint_min": [-math.inf, -3.14], "speed_scaling": math.nan}))
    assert got["joint_min"] == [-math.inf, -3.14]
    assert math.isnan(got["speed_scaling"])


def test_the_port_and_every_command_are_known():
    assert PORT == 5560
    assert COMMANDS["move_j"] == ("joints",) and COMMANDS["move_c"] == ("via", "pose")
    assert {"capabilities", "state", "stop", "gripper_move", "image"} <= set(COMMANDS)


# ----- the servo (v0.2.0): servo_start, servo (times, positions), servo_stop
def test_the_servo_commands_parse():
    assert parse_request(request("tok", "servo_start")) == ("tok", "servo_start", {})
    assert parse_request(request("tok", "servo_stop")) == ("tok", "servo_stop", {})
    args = {"times": [0.05, 0.1], "positions": [[0.0, 0.1], [0.0, 0.2]]}
    assert parse_request(request("tok", "servo", **args)) == ("tok", "servo", args)


def test_a_servo_batch_with_wrong_times_or_positions_is_refused():
    one = [[0.0, 0.1]]
    for args, why in [
        ({"times": [], "positions": []}, "times must be a non-empty list of numbers"),
        ({"times": [0.2, 0.1], "positions": one * 2}, "times must increase"),
        ({"times": [math.nan], "positions": one}, "times must be finite"),
        ({"times": [0.001 * (i + 1) for i in range(1001)], "positions": one * 1001}, "at most 1000 times"),
        ({"times": [0.1, 0.2], "positions": one}, "positions must have one joint list per time"),
        ({"times": [0.1], "positions": [[0.0, math.inf]]}, "positions must be finite"),
        ({"times": [0.1], "positions": [[]]}, "positions must be lists of numbers"),
    ]:
        with pytest.raises(ProtocolError, match=why):
            parse_request(request("tok", "servo", **args))


# ----- recording (v0.3.0): record_start (task), record_stop (keep), record_status
def test_the_recording_commands_parse():
    task = {"task": "pick the red cube, put it in the box"}
    assert parse_request(request("tok", "record_start", **task)) == ("tok", "record_start", task)
    assert parse_request(request("tok", "record_stop")) == ("tok", "record_stop", {})
    assert parse_request(request("tok", "record_stop", keep=False)) == ("tok", "record_stop", {"keep": False})
    assert parse_request(request("tok", "record_status")) == ("tok", "record_status", {})


def test_a_task_is_text_of_at_most_1000_characters():
    assert parse_request(request("tok", "record_start", task="x" * 1000))[2] == {"task": "x" * 1000}
    for task, why in [
        ("", "task must be what the demonstration does"),
        ("   ", "task must be what the demonstration does"),
        (3, "task must be what the demonstration does"),
        ("x" * 1001, "task: at most 1000 characters"),
    ]:
        with pytest.raises(ProtocolError, match=why):
            parse_request(request("tok", "record_start", task=task))
    with pytest.raises(ProtocolError, match="record_start needs task"):
        parse_request(request("tok", "record_start"))
    with pytest.raises(ProtocolError, match="keep must be true or false"):
        parse_request(request("tok", "record_stop", keep="yes"))


# ----- jogging and outcomes (v0.4.0): jog_start (gripper_force), jog_stop, jog_status; record_stop (outcome, score)
def test_jog_commands():
    assert parse_request(request("tok", "jog_start")) == ("tok", "jog_start", {})
    assert parse_request(request("tok", "jog_start", gripper_force=40.0))[2] == {"gripper_force": 40.0}
    assert parse_request(request("tok", "jog_stop")) == ("tok", "jog_stop", {})
    assert parse_request(request("tok", "jog_status")) == ("tok", "jog_status", {})
    with pytest.raises(ProtocolError, match="jog_stop doesn't take gripper_force"):
        parse_request(request("tok", "jog_stop", gripper_force=1))


def test_outcome_is_success_or_failure():
    for outcome in ("success", "failure"):
        assert parse_request(request("tok", "record_stop", outcome=outcome))[2] == {"outcome": outcome}
    for outcome in ("ok", "", "Success", None, True, 1):
        with pytest.raises(ProtocolError, match="outcome must be"):
            parse_request(request("tok", "record_stop", outcome=outcome))


def test_score_is_a_fraction():
    for score in (0, 0.5, 1, 1.0):
        assert parse_request(request("tok", "record_stop", score=score))[2] == {"score": score}
    for score in (1.2, -0.1, float("nan"), float("inf"), True, "1", None):
        with pytest.raises(ProtocolError, match="score must be a number from 0 to 1"):
            parse_request(request("tok", "record_stop", score=score))


def test_gripper_force_is_an_amount():
    for force in (-1, "x", True, float("nan")):
        with pytest.raises(ProtocolError, match="gripper_force must be a number, 0 or more"):
            parse_request(request("tok", "jog_start", gripper_force=force))


# ----- calibrating a camera (v0.5.0)
def test_the_calibration_commands_parse():
    for command, args in [
        ("calibration_select", {"camera": "cam1"}),
        ("calibration_select", {"camera": "cam1", "mount": "tool"}),
        ("calibration_live", {"camera": "cam2", "on": True}),
        ("calibration_step", {"camera": "cam2", "step": "collect_main"}),
        ("calibration_stop", {}),
        ("calibration_status", {}),
        ("calibration_image", {}),
    ]:
        assert parse_request(request("t", command, **args)) == ("t", command, args)


def test_a_calibration_step_or_mount_must_be_one_of_theirs():
    for command, args, why in [
        ("calibration_step", {"camera": "cam1", "step": "run"}, "step must be one of plan_main"),
        ("calibration_step", {"camera": "cam1", "step": ["solve"]}, "step must be one of"),
        ("calibration_select", {"camera": "cam1", "mount": "wrist"}, "mount must be one of fixed, tool"),
        ("calibration_live", {"camera": "cam1", "on": 1}, "on must be true or false"),
        ("calibration_live", {"camera": "", "on": True}, "camera must be a name"),
        ("calibration_select", {"camera": "cam1", "board": "small"}, "doesn't take board"),
    ]:
        with pytest.raises(ProtocolError, match=why):
            parse_request(request("t", command, **args))
