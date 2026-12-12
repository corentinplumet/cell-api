"""The teams' client: a hackathon cell's robot, gripper and cameras from a laptop, through the cell's gateway
(https://cell-api.readthedocs.io).

    from cell_api import Cell

    cell = Cell("10.0.0.20", "<your team's token>")
    print(cell.capabilities()["joint_names"])
    cell.move_j([0.0, -1.57, 1.57, -1.57, -1.57, 0.0], speed=0.2)

Each call is one request and the cell's answer: what the cell says, or CellError with its reason (a refused or failed
command). A move returns once the arm has stopped; stop() works from another thread meanwhile. Nothing is sent to a
cell not reachable within connect_timeout_s (Unreachable, "nothing sent"): a move never runs late, when the cell comes
back. A quick call unanswered past timeout_s, a move, a gripper motion or enable past move_timeout_s, raises
NoAnswer; a move or a gripper motion left unanswered is stopped first, so the arm never goes on unseen.
"""

from __future__ import annotations

from collections.abc import Iterable

import zmq

from cell_api.protocol import PORT, CellError, parse_reply, request

STOP_TIMEOUT_S = 5.0  # the stop sent after a move the cell left unanswered
# what a motion left unanswered gets: the arm's or the gripper's stop
STOPS = {
    "move_j": "stop",
    "move_l": "stop",
    "move_c": "stop",
    "gripper_move": "gripper_stop",
    "gripper_open": "gripper_stop",
    "gripper_close": "gripper_stop",
}
# answered when the arm or the gripper is done, the recording begun or closed: move_timeout_s
LONG = (*STOPS, "enable", "record_start", "record_stop")


class NoAnswer(CellError):
    """The cell didn't answer in time (a wrong address, the gateway not running, the Wi-Fi)."""


class Unreachable(NoAnswer):
    """The cell couldn't be reached: nothing was sent."""


def floats(values: Iterable[float]) -> list[float]:
    """A list, tuple or numpy array as the protocol's list of numbers."""
    return [float(v) for v in values]


class Cell:
    def __init__(
        self,
        host: str,
        token: str,
        port: int = PORT,
        timeout_s: float = 30.0,
        move_timeout_s: float = 600.0,
        connect_timeout_s: float = 3.0,
    ):
        """timeout_s: a quick call's answer (state, image, stop, ...); move_timeout_s: a move's, a gripper motion's
        or enable's (they answer when done); connect_timeout_s: reaching the cell, before anything is sent."""
        self.host, self.port = host, port
        self.timeout_s, self.move_timeout_s = timeout_s, move_timeout_s
        self.connect_timeout_s = connect_timeout_s
        self._token = token
        self._ctx: zmq.Context = zmq.Context.instance()

    def __repr__(self) -> str:  # never the token
        return f"Cell({self.host!r}, port={self.port})"

    # ----- the robot
    def capabilities(self) -> dict:
        """What the robot and the cell can do: joint_names (the order of every joint list), joint_min / joint_max
        (rad), joint_velocity_max, commands, outputs, measured, the state's rate, ..."""
        return self._call("capabilities")

    def state(self) -> dict:
        """The latest sample: position (rad, in joint_names' order), tcp_pose [x, y, z, qx, qy, qz, qw] (m, base
        frame), mode ("ready", "protective_stop", ...), moving, stamp and age_s (s), ... NaN where the robot gives
        nothing."""
        return self._call("state")

    def move_j(self, joints, speed: float = 0.0, acceleration: float = 0.0) -> str:
        """To these joint positions (rad), linear in joint space; speed in rad/s (0: the cell's default)."""
        return self._call(
            "move_j", joints=floats(joints), speed=float(speed), acceleration=float(acceleration)
        )

    def move_l(self, pose, speed: float = 0.0, acceleration: float = 0.0) -> str:
        """The tool in a straight line to pose [x, y, z, qx, qy, qz, qw] (m, base frame); speed in m/s."""
        return self._call(
            "move_l", pose=floats(pose), speed=float(speed), acceleration=float(acceleration)
        )

    def move_c(self, via, pose, speed: float = 0.0, acceleration: float = 0.0) -> str:
        """The tool along the arc from here through via to pose (both [x, y, z, qx, qy, qz, qw])."""
        return self._call(
            "move_c",
            via=floats(via),
            pose=floats(pose),
            speed=float(speed),
            acceleration=float(acceleration),
        )

    def stop(self) -> str:
        """Stops the arm (a move running ends with CellError "stopped ...")."""
        return self._call("stop")

    def enable(self, on: bool = True) -> str:
        """Power and brakes: on (powered, brakes released) or off."""
        return self._call("enable", on=on)

    def recover(self) -> str:
        """After a protective stop (never an emergency stop: that is the people at the cell's)."""
        return self._call("recover")

    def freedrive(self, on: bool) -> str:
        """The arm guided by hand (on), or holding its position again (off)."""
        return self._call("freedrive", on=on)

    def set_output(self, name: str, value: bool) -> str:
        """A digital output the cell lists (capabilities()["outputs"]) on or off."""
        return self._call("set_output", name=name, value=value)

    # ----- the gripper
    def gripper_state(self) -> dict:
        """The gripper's latest state: width (m), busy, grip_detected, stamp, ..."""
        return self._call("gripper_state")

    def gripper_open(self) -> str:
        """Opens the gripper fully; returns once it has stopped."""
        return self._call("gripper_open")

    def gripper_close(self) -> str:
        """Closes the gripper (on a part, or fully); returns once it has stopped."""
        return self._call("gripper_close")

    def gripper_move(self, width: float, force: float) -> dict:
        """To width (m) with at most force (N): {"width", "holding", "reached_goal"} once it has stopped."""
        return self._call("gripper_move", width=float(width), force=float(force))

    def gripper_stop(self) -> str:
        """Stops the gripper where it is."""
        return self._call("gripper_stop")

    # ----- the servo: batches of timed joint targets, the arm following them smoothly
    def servo_start(self) -> str:
        """Starts the servo: the arm held where it is until the first batch. Moves and freedrive are refused
        until servo_stop(). Send the first batch within 1 s: without one the cell ends the servo (as when your
        program stops sending)."""
        return self._call("servo_start")

    def servo(self, times, positions) -> str:
        """One batch: the arm at positions[i] (rad, one list per time, in capabilities()["joint_names"] order)
        times[i] seconds after the batch reaches the cell (increasing, at most 3 s ahead). It replaces the rest
        of the last batch; after its last point the arm holds there. No batch for 1 s after the last one ran
        out: the cell ends the servo. A refused batch raises CellError with the reason (the last one runs on)."""
        return self._call("servo", times=floats(times), positions=[floats(p) for p in positions])

    def servo_stop(self) -> str:
        """Ends the servo: the arm stops where it is. The answer: how the cell's servo loop kept its timing."""
        return self._call("servo_stop")

    # ----- recording demonstrations: the cell records them and uploads them for your team's training
    def record_start(self, task: str) -> str:
        """Starts recording an episode: the robot's state, the gripper's, every camera (at its dataset size and rate),
        whatever moves the arm (freedrive, the servo, moves). task: what the demonstration does, in your words (the
        dataset's task; at most 1000 characters). Answers once the recording runs: the episode's id. Refused, with
        the reason, while an episode records, when a camera is too slow or the cell's disk short."""
        return self._call("record_start", task=task)

    def record_stop(self, keep: bool = True, outcome: str | None = None, score: float | None = None) -> str:
        """Ends the episode: kept, it is uploaded for your team (within minutes); keep=False deletes it. outcome:
        "success" or "failure", how the demonstration went; score: a number from 0 to 1, how well (each stored with
        the episode for your training, sent only when given). The answer: the episode's id, its length, where it
        goes. Refused, with the reason, when no episode records or an outcome or score isn't valid."""
        args: dict = {"keep": bool(keep)}
        if outcome is not None:
            args["outcome"] = outcome
        if score is not None:
            args["score"] = score
        return self._call("record_stop", **args)

    def record_status(self) -> dict:
        """{"recorder": recording or not (the episode, its task, its seconds so far, the last one ended, the free
        disk), "uploads": the episodes waiting, the one uploading, the last ones uploaded, the last error}."""
        return self._call("record_status")

    # ----- jogging: a gamepad (or SpaceMouse) plugged into the cell's computer drives the arm
    def jog_start(self, gripper_force: float | None = None) -> str:
        """Turns jogging on: the gamepad or SpaceMouse plugged into the cell's computer drives the arm (the docs'
        Jogging page). gripper_force: the grip's force in N (sent only when given; else the gripper's own default).
        While jogging, moves, the servo and freedrive from here are refused until jog_stop(). Answers a message.
        Refused, with the reason, when no device is plugged in, the robot is busy or doesn't support it."""
        if gripper_force is None:
            return self._call("jog_start")
        return self._call("jog_start", gripper_force=gripper_force)

    def jog_stop(self) -> str:
        """Turns jogging off: the arm stops and moves from here are accepted again (stop() ends jogging too).
        Answers a message."""
        return self._call("jog_stop")

    def jog_status(self) -> dict:
        """Whether the cell is jogging (and the device that drives it, the speed, the gripper's force), as the cell
        reports it."""
        return self._call("jog_status")

    # ----- the cameras
    def image(self, camera: str) -> bytes:
        """The camera's latest frame, as a JPEG: its full frame, or its smaller one once the cell has recorded (not
        always the recorded frames' size: the docs' Running a policy page)."""
        frames = self._exchange("image", camera=camera)
        if len(frames) < 2:
            raise CellError(f"image: the cell's answer has no JPEG for {camera}")
        return frames[1]

    def image_array(self, camera: str):
        """image() as a BGR array (OpenCV's order; needs numpy and opencv-python: the
        client's images extra, the docs' Install page)."""
        try:
            import cv2
            import numpy as np
        except ImportError as e:
            raise ImportError(
                f"image_array needs numpy and opencv-python: the client's images extra (https://cell-api.readthedocs.io/en/latest/get-started/install/; "
                f"{e})"
            ) from None
        return cv2.imdecode(np.frombuffer(self.image(camera), np.uint8), cv2.IMREAD_COLOR)

    # ----- calibrating a camera: its intrinsics and where it is, from a ChArUco board the robot moves around
    def calibrate(self, camera: str, mount: str | None = None) -> dict | None:
        """Opens the calibration window for this camera and returns when it is closed: the camera's view with the
        board found on it, its buttons in order (Live view ON / OFF, 1. Plan main ... 6. Save, STOP), the step's
        state and the calibration's log. mount: "fixed" (a camera fixed in the cell: the gripper holds the board) or
        "tool" (a camera on the gripper: the board lies on the table); None: where its last calibration says, else
        fixed. Plan and Collect move the arm: someone at the emergency stop. The answer: the calibration's last
        progress (its result after a solve). The camera's view needs the images extra (the docs' Install page)."""
        from cell_api.wizard import run  # tkinter: loaded only for the window

        return run(self, camera, mount)

    def calibration_select(self, camera: str, mount: str | None = None) -> str:
        """Makes `camera` the one to calibrate, on `mount` ("fixed" or "tool"; None: its last calibration's, else
        fixed). Refused while a step runs. Answers a message."""
        if mount is None:
            return self._call("calibration_select", camera=camera)
        return self._call("calibration_select", camera=camera, mount=mount)

    def calibration_live(self, camera: str, on: bool) -> str:
        """The live view of `camera` on: the arm goes slack (freedrive) and the view shows the board as the camera
        sees it, and where to put it; off: the arm holds its position again. Answers a message."""
        return self._call("calibration_live", camera=camera, on=bool(on))

    def calibration_step(self, camera: str, step: str) -> str:
        """Starts one step of `camera`'s calibration (protocol.CALIBRATION_STEPS, in order: plan_main,
        collect_main, plan_val, collect_val, solve, save) and answers once it has started: calibration_status()
        follows it. Plan and Collect move the arm, and are refused while the live view runs."""
        return self._call("calibration_step", camera=camera, step=step)

    def calibration_stop(self) -> str:
        """Stops the running step (a moving arm stops) or the live view."""
        return self._call("calibration_stop")

    def calibration_status(self) -> dict:
        """{"progress": the camera, mount, board, step, running, pose / poses, ready (the live view: the board
        placed), ok, message and result (after solve); "state": the step's state in words; "log": the calibration's
        latest log lines, [number, text]; "image_stamp": the latest calibration_image()'s time (s), or None}."""
        return self._call("calibration_status")

    def calibration_image(self) -> bytes:
        """The calibration's latest view, as a JPEG: the camera's image with the board found on it (green), the
        boards collected so far (orange) and the step's text."""
        frames = self._exchange("calibration_image")
        if len(frames) < 2:
            raise CellError("calibration_image: the cell's answer has no JPEG")
        return frames[1]

    # ----- one request, its answer
    def _call(self, command: str, **args):
        return parse_reply(self._exchange(command, **args)[0])

    def _exchange(self, command: str, **args) -> list[bytes]:
        """The answer's frames, the first checked (CellError when the cell refused or failed)."""
        try:
            timeout = self.move_timeout_s if command in LONG else self.timeout_s
            frames = self._ask(command, timeout, **args)
        except Unreachable:
            raise  # nothing sent: nothing to stop
        except NoAnswer as e:
            if command not in STOPS:
                raise
            stop = STOPS[command]
            try:
                said = parse_reply(self._ask(stop, STOP_TIMEOUT_S)[0])
            except CellError as failed:
                what = "gripper" if stop == "gripper_stop" else "arm"
                raise NoAnswer(
                    f"{e}: {stop} unanswered too: the {what} may still be moving ({failed})"
                ) from None
            raise NoAnswer(f"{e}: {stop} sent ({said})") from None
        parse_reply(frames[0])
        return frames

    def _ask(self, command: str, timeout_s: float, **args) -> list[bytes]:
        """One REQ socket per call: another thread's stop() goes out while a move waits, and a call left unanswered
        leaves no socket behind. Sent only on a connection that is up (IMMEDIATE): never queued for later."""
        s = self._ctx.socket(zmq.REQ)
        s.setsockopt(zmq.LINGER, 0)
        s.setsockopt(zmq.IMMEDIATE, 1)
        try:
            try:
                s.connect(f"tcp://{self.host}:{self.port}")
            except zmq.ZMQError as e:  # not an address at all: a placeholder left in, a typo
                raise Unreachable(
                    f"{self.host!r} isn't an address a cell can be reached at: nothing sent (the cell's address, "
                    f"as the organisers gave it; {e})"
                ) from None
            if not s.poll(self.connect_timeout_s * 1000, zmq.POLLOUT):
                raise Unreachable(
                    f"the cell at {self.host}:{self.port} isn't reachable: nothing sent (its address, your "
                    "Wi-Fi, the cell started?)"
                )
            s.send(request(self._token, command, **args), zmq.NOBLOCK)
            if not s.poll(timeout_s * 1000):
                raise NoAnswer(
                    f"no answer from the cell at {self.host}:{self.port} in {timeout_s:g} s"
                )
            return s.recv_multipart()
        finally:
            s.close()
