"""cell_api.Cell, the teams' client, against a fake gateway: a ZeroMQ ROUTER in a thread answering canned replies
(no ROS)."""

import socket
import threading
import time

import pytest

zmq = pytest.importorskip("zmq")

from cell_api.protocol import reply  # noqa: E402

from cell_api import Cell, CellError, NoAnswer  # noqa: E402
from conftest import TOKEN, FakeGateway  # noqa: E402


def test_move_j_returns_the_result_message(gateway):
    gateway.replies["move_j"] = (0.0, [reply("target reached")])
    cell = Cell("127.0.0.1", TOKEN, port=gateway.port)
    assert cell.move_j((0.1, 0.2), speed=0.3) == "target reached"
    assert gateway.requests == [
        (TOKEN, "move_j", {"joints": [0.1, 0.2], "speed": 0.3, "acceleration": 0.0})
    ]


def test_a_refusal_raises_with_the_reason(gateway):
    gateway.replies["move_j"] = (0.0, [reply(error="the UR has 6 joints")])
    with pytest.raises(CellError, match="the UR has 6 joints"):
        Cell("127.0.0.1", TOKEN, port=gateway.port).move_j([0.0] * 7)


def test_stop_from_another_thread_during_a_move(gateway):
    gateway.replies["move_j"] = (1.0, [reply("target reached")])
    gateway.replies["stop"] = (0.0, [reply("stopped")])
    cell = Cell("127.0.0.1", TOKEN, port=gateway.port)
    moved: list[str] = []
    mover = threading.Thread(target=lambda: moved.append(cell.move_j([0.1, 0.2])))
    mover.start()
    end = time.monotonic() + 2.0
    while not gateway.requests and time.monotonic() < end:
        time.sleep(0.01)
    asked = time.monotonic()
    assert cell.stop() == "stopped"
    assert time.monotonic() - asked < 0.5 and mover.is_alive()
    mover.join(timeout=3.0)
    assert moved == ["target reached"]


def test_a_silent_gateway_times_out_with_a_clear_error(gateway):
    cell = Cell("127.0.0.1", TOKEN, port=gateway.port, timeout_s=0.5)
    started = time.monotonic()
    with pytest.raises(
        CellError, match=f"no answer from the cell at 127.0.0.1:{gateway.port} in 0.5 s"
    ):
        cell.state()
    assert time.monotonic() - started < 1.5
    gateway.replies["state"] = (0.0, [reply({"position": [0.1]})])
    assert cell.state() == {"position": [0.1]}  # the next call, on a new socket, is answered


def test_a_move_left_unanswered_is_stopped(gateway):
    """The arm never goes on unseen: a move the cell doesn't answer in time is stopped, and the error says so."""
    gateway.replies["stop"] = (0.0, [reply("stopped")])
    cell = Cell("127.0.0.1", TOKEN, port=gateway.port, move_timeout_s=0.5)
    with pytest.raises(CellError, match=r"no answer .* in 0\.5 s: stop sent \(stopped\)"):
        cell.move_l([0.3, 0.0, 0.2, 0.0, 1.0, 0.0, 0.0])
    assert [r[1] for r in gateway.requests] == ["move_l", "stop"]
    del gateway.replies["stop"]
    with pytest.raises(CellError, match="stop unanswered too: the arm may still be moving"):
        cell.move_j([0.1])


def test_moves_wait_longer_than_quick_calls(gateway):
    """A move takes as long as the arm needs: timeout_s, lowered for quick errors, never stops a healthy move."""
    gateway.replies["move_j"] = (1.0, [reply("target reached")])
    gateway.replies["gripper_close"] = (1.0, [reply("holding a part")])
    cell = Cell("127.0.0.1", TOKEN, port=gateway.port, timeout_s=0.5, move_timeout_s=3.0)
    assert cell.move_j([0.1]) == "target reached"
    assert cell.gripper_close() == "holding a part"
    assert [r[1] for r in gateway.requests] == ["move_j", "gripper_close"]  # nothing stopped
    with pytest.raises(NoAnswer, match=r"in 0\.5 s"):
        cell.state()


def test_an_unreachable_cell_gets_nothing_sent():
    """A move sent while the cell is unreachable never runs later, when the cell comes back (people may be at the
    arm by then): it isn't sent at all."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    cell = Cell("127.0.0.1", TOKEN, port=port, connect_timeout_s=0.5, move_timeout_s=3.0)
    back: list[FakeGateway] = []
    threading.Timer(1.0, lambda: back.append(FakeGateway(port))).start()
    started = time.monotonic()
    with pytest.raises(
        NoAnswer, match=f"the cell at 127.0.0.1:{port} isn't reachable: nothing sent"
    ):
        cell.move_j([0.1])
    assert time.monotonic() - started < 1.0
    time.sleep(2.0)  # the cell is back
    assert back and back[0].requests == []
    back[0].close()


def test_an_address_that_isnt_one_is_unreachable_not_a_zeromq_error():
    """A placeholder left in, a typo: the client's own error with what to check, as for any cell it can't reach."""
    from cell_api import Unreachable

    with pytest.raises(Unreachable, match="'<address>' isn't an address .* nothing sent"):
        Cell("<address>", TOKEN).capabilities()


def test_an_image_and_its_array(gateway):
    cv2 = pytest.importorskip("cv2")
    np = pytest.importorskip("numpy")
    ok, jpeg = cv2.imencode(".jpg", np.full((6, 8, 3), 128, np.uint8))
    info = {"camera": "cam1", "width": 8, "height": 6, "stamp": 100.5}
    gateway.replies["image"] = (0.0, [reply(info), jpeg.tobytes()])
    cell = Cell("127.0.0.1", TOKEN, port=gateway.port)
    assert cell.image("cam1") == jpeg.tobytes()
    assert cell.image_array("cam1").shape == (6, 8, 3)
    assert gateway.requests[-1] == (TOKEN, "image", {"camera": "cam1"})


def test_the_token_is_never_shown():
    assert TOKEN not in repr(Cell("10.0.0.20", TOKEN))


def test_the_servo_calls_send_their_commands(gateway):
    gateway.replies["servo_start"] = (0.0, [reply("servoing: the arm holds where it is")])
    gateway.replies["servo"] = (0.0, [reply("batch of 2 points, to 0.10 s ahead")])
    gateway.replies["servo_stop"] = (0.0, [reply("servo ended (servo_stop()): 12 periods")])
    cell = Cell("127.0.0.1", TOKEN, port=gateway.port)
    assert cell.servo_start() == "servoing: the arm holds where it is"
    assert cell.servo((0.05, 0.1), [(0.0, 0.1), (0.0, 0.2)]) == "batch of 2 points, to 0.10 s ahead"
    assert cell.servo_stop().startswith("servo ended")
    assert gateway.requests == [
        (TOKEN, "servo_start", {}),
        (TOKEN, "servo", {"times": [0.05, 0.1], "positions": [[0.0, 0.1], [0.0, 0.2]]}),
        (TOKEN, "servo_stop", {}),
    ]


def test_a_refused_batch_raises_with_the_reason(gateway):
    gateway.replies["servo"] = (0.0, [reply(error="refused: elbow_joint 90.0 deg outside -160.0 .. 0.0 deg")])
    with pytest.raises(CellError, match="elbow_joint 90.0 deg outside"):
        Cell("127.0.0.1", TOKEN, port=gateway.port).servo([0.1], [[0.0] * 6])


def test_the_recording_calls_send_their_commands(gateway):
    status = {"recorder": {"recording": False}, "uploads": {"queue": 1}}
    gateway.replies["record_start"] = (0.0, [reply("UR3_1-20261207-150405")])
    gateway.replies["record_stop"] = (0.0, [reply("UR3_1-20261207-150405: 4.2 s, kept")])
    gateway.replies["record_status"] = (0.0, [reply(status)])
    cell = Cell("127.0.0.1", TOKEN, port=gateway.port)
    assert cell.record_start("pick the red cube") == "UR3_1-20261207-150405"
    assert cell.record_stop() == "UR3_1-20261207-150405: 4.2 s, kept"
    cell.record_stop(keep=False)
    assert cell.record_status() == status
    assert gateway.requests == [
        (TOKEN, "record_start", {"task": "pick the red cube"}),
        (TOKEN, "record_stop", {"keep": True}),
        (TOKEN, "record_stop", {"keep": False}),
        (TOKEN, "record_status", {}),
    ]


def test_record_start_waits_as_long_as_a_move(gateway):
    """The cameras switch to their dataset mode first: longer than a quick call may wait."""
    gateway.replies["record_start"] = (0.5, [reply("UR3_1-20261207-150405")])
    cell = Cell("127.0.0.1", TOKEN, port=gateway.port, timeout_s=0.2, move_timeout_s=5.0)
    assert cell.record_start("pick") == "UR3_1-20261207-150405"


def test_a_refused_recording_raises_with_the_reason(gateway):
    gateway.replies["record_start"] = (0.0, [reply(error="cam2: 6 fps, its dataset rate 30")])
    with pytest.raises(CellError, match="cam2: 6 fps"):
        Cell("127.0.0.1", TOKEN, port=gateway.port).record_start("pick")


def test_jog_start_sends_the_force_only_when_given(gateway):
    gateway.replies["jog_start"] = (0.0, [reply("jogging")])
    gateway.replies["jog_stop"] = (0.0, [reply("jogging ended")])
    gateway.replies["jog_status"] = (0.0, [reply({"jogging": True})])
    cell = Cell("127.0.0.1", TOKEN, port=gateway.port)
    assert cell.jog_start() == "jogging"
    cell.jog_start(gripper_force=40)
    assert cell.jog_stop() == "jogging ended"
    assert cell.jog_status() == {"jogging": True}
    assert gateway.requests == [
        (TOKEN, "jog_start", {}),
        (TOKEN, "jog_start", {"gripper_force": 40.0}),
        (TOKEN, "jog_stop", {}),
        (TOKEN, "jog_status", {}),
    ]


def test_record_stop_sends_outcome_and_score(gateway):
    gateway.replies["record_stop"] = (0.0, [reply("kept")])
    cell = Cell("127.0.0.1", TOKEN, port=gateway.port)
    cell.record_stop()
    cell.record_stop(outcome="success")
    cell.record_stop(keep=False, outcome="failure", score=0.25)
    assert gateway.requests == [
        (TOKEN, "record_stop", {"keep": True}),
        (TOKEN, "record_stop", {"keep": True, "outcome": "success"}),
        (TOKEN, "record_stop", {"keep": False, "outcome": "failure", "score": 0.25}),
    ]


def test_a_bool_score_or_force_reaches_the_protocol_check_as_given(monkeypatch):
    """Not turned into 1.0 on the way: what the client sends is refused by the shared protocol check (the gateway's)."""
    from cell_api.protocol import ProtocolError, parse_request, request

    sent = []

    def ask(self, command, timeout_s, **args):
        sent.append(request(TOKEN, command, **args))
        return [reply("ok")]

    monkeypatch.setattr(Cell, "_ask", ask)
    cell = Cell("127.0.0.1", TOKEN)
    cell.record_stop(score=True)
    cell.jog_start(gripper_force=True)
    with pytest.raises(ProtocolError, match="score must be a number from 0 to 1"):
        parse_request(sent[0])
    with pytest.raises(ProtocolError, match="gripper_force must be a number, 0 or more"):
        parse_request(sent[1])


def test_the_calibration_calls_send_their_commands(gateway):
    status = {"progress": {"camera": "cam1", "step": "idle"}, "state": "idle (cam1)", "log": [], "image_stamp": None}
    for command, said in [
        ("calibration_select", "cam1 on tool"),
        ("calibration_live", "live view off"),
        ("calibration_step", "plan_main started"),
        ("calibration_stop", "nothing running"),
        ("calibration_status", status),
    ]:
        gateway.replies[command] = (0.0, [reply(said)])
    cell = Cell("127.0.0.1", TOKEN, port=gateway.port)
    assert cell.calibration_select("cam1") == "cam1 on tool"
    cell.calibration_select("cam1", "tool")
    cell.calibration_live("cam1", False)
    assert cell.calibration_step("cam1", "plan_main") == "plan_main started"
    cell.calibration_stop()
    assert cell.calibration_status() == status
    assert gateway.requests == [
        (TOKEN, "calibration_select", {"camera": "cam1"}),
        (TOKEN, "calibration_select", {"camera": "cam1", "mount": "tool"}),
        (TOKEN, "calibration_live", {"camera": "cam1", "on": False}),
        (TOKEN, "calibration_step", {"camera": "cam1", "step": "plan_main"}),
        (TOKEN, "calibration_stop", {}),
        (TOKEN, "calibration_status", {}),
    ]


def test_the_calibration_image_is_its_jpeg(gateway):
    gateway.replies["calibration_image"] = (0.0, [reply({"stamp": 12.5}), b"\xff\xd8 a jpeg"])
    assert Cell("127.0.0.1", TOKEN, port=gateway.port).calibration_image() == b"\xff\xd8 a jpeg"


def test_a_wrong_mount_is_said_before_any_window_opens():
    with pytest.raises(ValueError, match="mount must be one of fixed, tool"):
        Cell("127.0.0.1", TOKEN, port=1).calibrate("cam1", mount="wrist")
