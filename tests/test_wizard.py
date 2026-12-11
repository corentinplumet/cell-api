"""The calibration window (Cell.calibrate): which buttons take a click and the progress in words (no screen needed);
the window itself against a fake cell (skipped without a screen)."""

import threading
import time

import pytest

tk = pytest.importorskip("tkinter")

from cell_api import wizard  # noqa: E402
from cell_api.protocol import CellError  # noqa: E402

MOVING = ("plan_main", "collect_main", "plan_val", "collect_val")


def test_nothing_running_every_control_takes_a_click():
    assert all(wizard.controls({"step": "idle", "running": False}).values())


def test_the_live_view_leaves_what_doesnt_move_the_arm():
    on = wizard.controls({"step": "live", "running": True})
    assert on["live_off"] and on["solve"] and on["save"] and on["stop"]
    assert not any(on[name] for name in ("live_on", "mount", *MOVING))


def test_a_running_step_leaves_stop_and_live_off():
    on = wizard.controls({"step": "collect_main", "running": True})
    assert {name for name, enabled in on.items() if enabled} == {"stop", "live_off"}


def test_without_a_status_only_stop_and_live_off():
    assert {name for name, enabled in wizard.controls(None).items() if enabled} == {"stop", "live_off"}


def test_the_summary_says_the_pose_the_placing_and_the_result():
    progress = {"camera": "cam1", "mount": "tool", "board": "small", "step": "collect_main", "running": True}
    assert "pose 3 of 16" in wizard.summary({**progress, "pose": 3, "poses": 16})
    live = {**progress, "step": "live"}
    assert "place the board" in wizard.summary(live)
    assert "Live view OFF, then 1. Plan main" in wizard.summary({**live, "ready": True})
    solved = {**progress, "step": "solve", "running": False, "ok": True, "result": {"passed": True}}
    assert "PASSED: 6. Save" in wizard.summary(solved)
    assert "calibration FAILED" in wizard.summary({**solved, "ok": False, "result": {"passed": False}})


def test_the_view_fits_a_small_screen_and_stays_whole_on_a_large_one():
    assert wizard.view_size((1280, 800)) == (960, 400)  # a 2560 x 1600 laptop at 200 %
    assert wizard.view_size((1920, 1080)) == (960, 600)
    assert wizard.view_size((800, 500)) == (500, 200)


class FakeCell:
    """The calibration_* calls, recorded; the status as the test sets it; a refusal for a moving step while live."""

    host = "the cell"

    def __init__(self):
        self.calls: list[tuple] = []
        self.lock = threading.Lock()
        self.status = {
            "progress": {"camera": "cam1", "mount": "fixed", "board": "small", "step": "idle", "running": False},
            "state": "idle (cam1)",
            "log": [],
            "image_stamp": None,
        }
        self.jpeg = b""

    def set(self, **changes):
        with self.lock:
            progress = changes.pop("progress", None)
            if progress is not None:
                self.status["progress"] = {**self.status["progress"], **progress}
            self.status.update(changes)

    def calibration_select(self, camera, mount=None):
        self.calls.append(("select", camera, mount))
        return f"{camera} on {mount}"

    def calibration_live(self, camera, on):
        self.calls.append(("live", camera, on))
        return "live view off" if not on else "live started"

    def calibration_step(self, camera, step):
        self.calls.append(("step", camera, step))
        if step in MOVING and self.status["progress"]["step"] == "live":
            raise CellError("LIVE OFF first")
        return f"{step} started: progress in the log"

    def calibration_stop(self):
        self.calls.append(("stop",))
        return "stopping collect_main"

    def calibration_status(self):
        with self.lock:
            return {**self.status, "progress": dict(self.status["progress"]), "log": list(self.status["log"])}

    def calibration_image(self):
        self.calls.append(("image",))
        return self.jpeg


@pytest.fixture
def window():
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("no screen for a window")
    root.withdraw()
    cell = FakeCell()
    w = wizard.Wizard(cell, "cam1", "tool", root)
    yield cell, w, root
    w.closed.set()
    try:
        root.destroy()
    except tk.TclError:
        pass  # closed by the test


def pump(root, condition, seconds=3.0) -> bool:
    """The window's events until condition() (the threads' news arrive on the window's own loop)."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        root.update()
        if condition():
            return True
        time.sleep(0.02)
    return condition()


def logged(w) -> str:
    return w.log.get("1.0", "end")


def test_the_window_selects_its_camera_on_its_mount_first(window):
    cell, w, root = window
    assert pump(root, lambda: ("select", "cam1", "tool") in cell.calls)
    assert pump(root, lambda: "select cam1: cam1 on tool" in logged(w))


def test_a_click_reaches_the_cell_and_its_answer_the_log(window):
    cell, w, root = window
    w.buttons["plan_main"].invoke()
    w.buttons["stop"].invoke()
    assert pump(root, lambda: ("step", "cam1", "plan_main") in cell.calls and ("stop",) in cell.calls)
    assert pump(root, lambda: "1. Plan main: plan_main started" in logged(w))


def test_a_running_step_greys_the_other_buttons_and_says_the_pose(window):
    cell, w, root = window
    cell.set(progress={"step": "collect_main", "running": True, "pose": 3, "poses": 16}, state="collect_main")
    assert pump(root, lambda: not w.buttons["plan_main"].enabled)
    assert w.buttons["stop"].enabled and w.buttons["live_off"].enabled and not w.buttons["save"].enabled
    assert "pose 3 of 16" in w.summary.cget("text") and w.state.cget("text") == "collect_main"
    w.buttons["plan_main"].invoke()  # greyed: nothing sent
    cell.set(progress={"step": "collect_main", "running": False, "ok": True})
    assert pump(root, lambda: w.buttons["plan_main"].enabled)
    assert ("step", "cam1", "plan_main") not in cell.calls


def test_a_refusal_is_said_in_the_log(window):
    cell, w, root = window
    cell.set(progress={"step": "live", "running": False})
    w.buttons["collect_main"].invoke()
    assert pump(root, lambda: "2. Collect main: refused: LIVE OFF first" in logged(w))


def test_the_mount_shown_is_the_calibrations(window):
    cell, w, root = window
    cell.set(progress={"mount": "tool"})
    assert pump(root, lambda: w.mount.get() == "tool")


def test_each_log_line_is_written_once(window):
    cell, w, root = window
    cell.set(log=[[0, "===== plan_main ====="], [1, "16 poses planned"]])
    assert pump(root, lambda: "16 poses planned" in logged(w))
    cell.set(log=[[1, "16 poses planned"], [2, "4 dropped"]])
    assert pump(root, lambda: "4 dropped" in logged(w))
    assert logged(w).count("16 poses planned") == 1


def test_a_new_view_is_fetched_once_and_shown(window):
    cv2 = pytest.importorskip("cv2")
    np = pytest.importorskip("numpy")
    cell, w, root = window
    cell.jpeg = cv2.imencode(".jpg", np.full((60, 80, 3), 200, np.uint8))[1].tobytes()
    cell.set(image_stamp=12.5)
    assert pump(root, lambda: w.photo is not None)
    assert (w.photo.width(), w.photo.height()) == (80, 60)  # smaller than the view: as it came
    time.sleep(3 * wizard.POLL_S)
    assert cell.calls.count(("image",)) == 1  # the same stamp: not fetched again


def test_without_a_status_the_window_says_why_and_greys_the_steps(window):
    cell, w, root = window

    def unreachable():
        raise CellError("no answer from the cell in 30 s")

    cell.calibration_status = unreachable
    assert pump(root, lambda: "no status from the cell: no answer" in w.state.cget("text"))
    assert not w.buttons["plan_main"].enabled and w.buttons["stop"].enabled


def test_closing_during_the_live_view_turns_it_off(window):
    cell, w, root = window
    cell.set(progress={"step": "live", "running": True})
    assert pump(root, lambda: (w.progress or {}).get("step") == "live")
    w.close()
    assert ("live", "cam1", False) in cell.calls
    assert w.closed.is_set()


def test_closing_while_idle_sends_nothing(window):
    cell, w, root = window
    assert pump(root, lambda: w.progress is not None)
    before = [c for c in cell.calls if c != ("image",)]
    w.close()
    assert [c for c in cell.calls if c != ("image",)] == before and w.closed.is_set()
