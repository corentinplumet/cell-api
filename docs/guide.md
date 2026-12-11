# Guide

Each cell's robot, gripper and cameras answer your Python program on your laptop, over the event's Wi-Fi. No ROS on
your laptop: `cell_api` talks to the cell's **gateway** (a program on the cell's own computer), which drives the robot
for you. The same calls work on every robot; what each one can do is in its `capabilities()`.

!!! warning "Safety first"
    Someone at the cell's emergency stop, the first time and every time your program moves the arm in a new way.
    Start slow (`speed=0.1`), with small moves. `stop()` stops the arm at any time.

## Install

Python 3.10 or newer, on your laptop:

```bash
pip install "cell-api @ https://github.com/corentinplumet/cell-api/archive/refs/tags/v0.4.0.zip"
# or, for images as arrays (+ numpy and opencv-python):
pip install "cell-api[images] @ https://github.com/corentinplumet/cell-api/archive/refs/tags/v0.4.0.zip"
```

This is the version the cells run (0.4.0). When the organisers announce a new one, run the same command with its
number: pip replaces the old one. No git needed.

## Connect

The organisers give your team two things: **the cell's address** and **your team's token** (only your cell answers
it).

```python
from cell_api import Cell, CellError

cell = Cell("10.0.0.20", "<your team's token>")
caps = cell.capabilities()
print(caps["robot"], caps["joint_names"], caps["commands"])
print(cell.state()["position"])
```

Then run the first program, [`examples/first_steps.py`](https://github.com/corentinplumet/cell-api/blob/main/examples/first_steps.py):
it prints what the cell says, moves one joint 5° and back after you type `go`, opens and closes the gripper, and
saves an image. It isn't installed by pip: download it ([first_steps.py](https://raw.githubusercontent.com/corentinplumet/cell-api/v0.4.0/examples/first_steps.py)) or clone the repository.

```bash
python examples/first_steps.py --host 10.0.0.20 --token <your team's token>
```

## Conventions

- **Units**: SI everywhere: radians, metres, seconds, newtons. Joint speeds in rad/s, tool speeds in m/s.
- **Joints**: every joint list is in `capabilities()["joint_names"]` order (6 on a UR, 7 on a KUKA iiwa).
- **Poses**: `[x, y, z, qx, qy, qz, qw]`, metres and a unit quaternion (x, y, z, w), in the robot's base frame.
- **Nothing measured** is `NaN` (`math.isnan`), never a made-up value; a joint without limits has `-inf` / `inf`.
- **Time**: `stamp` is the cell's own clock (seconds); `age_s` is how old the sample was when the cell answered.

## The calls

| Call | What | Returns |
| --- | --- | --- |
| `capabilities()` | what this robot and cell can do: `robot`, `joint_names`, `joint_min` / `joint_max` (rad), `joint_velocity_max`, `commands` (the robot calls it takes), `outputs` (for `set_output`), `measured` (the state's fields it measures), `state_rate_hz` | dict |
| `state()` | the latest sample: `position`, `velocity` (rad, rad/s), `effort` (Nm), `tcp_pose`, `tcp_twist`, `wrench`, `mode` (`"ready"`, `"disabled"`, `"freedrive"`, `"paused"`, `"protective_stop"`, `"emergency_stop"`, `"error"`, `"unknown"`), `moving`, `speed_scaling`, `digital_in` / `digital_out` (bit i = i/o i), `extras`, `stamp`, `age_s` | dict |
| `move_j(joints, speed=0, acceleration=0)` | to these joint positions (rad), linear in joint space; `speed` in rad/s (0: the cell's default) | the cell's message, once the arm has stopped |
| `move_l(pose, speed=0, acceleration=0)` | the tool in a straight line to `pose`; `speed` in m/s | message |
| `move_c(via, pose, speed=0, acceleration=0)` | the tool along the arc from here through `via` to `pose` | message |
| `stop()` | stops the arm; a move running ends with a `CellError` ("stopped ...") | message |
| `enable(on=True)` | power and brakes on (or off) | message |
| `recover()` | clears a protective stop; never an emergency stop: that is the people at the cell's | message |
| `freedrive(on)` | the arm guided by hand (`True`), or holding again (`False`) | message |
| `set_output(name, value)` | one of the cell's digital outputs (`capabilities()["outputs"]`) on or off | message |
| `gripper_state()` | `width` (m), `busy`, `grip_detected`, ... | dict |
| `gripper_open()`, `gripper_close()`, `gripper_stop()` | | message |
| `gripper_move(width, force)` | to `width` (m) with at most `force` (N) | `{"width", "holding", "reached_goal"}` |
| `image(camera)` | the camera's latest frame (`"cam1"`, ...): full resolution, or the dataset's size once the cell has recorded ([recording](#recording-demonstrations)) | JPEG bytes |
| `image_array(camera)` | the same as a BGR array (needs `cell-api[images]`) | numpy array |
| `servo_start()`, `servo(times, positions)`, `servo_stop()` | the arm following batches of timed joint targets: [the servo](#the-servo) | message |
| `record_start(task)`, `record_stop(keep=True, outcome=None, score=None)`, `record_status()` | your demonstrations recorded on the cell and uploaded for your training: [recording](#recording-demonstrations) | the episode's id; message; dict |
| `jog_start(gripper_force=None)`, `jog_stop()`, `jog_status()` | the arm driven by a gamepad or SpaceMouse on the cell: [jogging](jogging.md) | message; message; dict |

A robot call the robot doesn't support is refused with the reason: check `capabilities()["commands"]` first. A KUKA
iiwa, for instance, takes `move_j`, `stop` and `recover` only, and each of its moves waits for the operator to hold its
enabling switch. The gripper and image calls work when the cell has a gripper and cameras; otherwise they are refused
with the reason too.

Every call, its arguments and what it raises: the [reference](reference.md).

## The servo

`move_j` and the other moves are one planned motion each, waited for. A policy (a model choosing the next motion from
the cameras) or a teleoperation device drives the arm differently: with **batches of timed targets**, "in 0.05 s be
here, in 0.10 s there...", each new batch replacing the rest of the last, the arm following smoothly. That is the
servo:

```python
import math, time

cell.servo_start()                                    # the arm held where it is
start = cell.state()["position"]
times = [0.05 * (k + 1) for k in range(20)]           # the next second, 20 points
began = time.monotonic()
while (now := time.monotonic() - began) < 10.0:
    wave = [list(start) for _ in times]               # the last joint waving +-5 deg, one wave per 5 s
    for t, q in zip(times, wave):
        q[-1] += math.radians(5) * math.sin(2 * math.pi * (now + t) / 5.0)
    cell.servo(times, wave)                           # a new batch every 0.1 s
    time.sleep(0.1)
cell.servo_stop()                                     # the arm stops where it is
```

- **A batch**: `times` in seconds from when it reaches the cell (increasing, at most 3 s ahead, at most 1000 of them),
  `positions` one joint list per time (rad, `capabilities()["joint_names"]` order), inside the joint ranges. After its
  last point the arm holds there.
- **The cell keeps it safe**: at most 0.5 rad/s per joint, a capped acceleration, and its target never more than
  0.1 rad from where the arm is (an arm slowed by the pendant's speed slider waits for it: the batches still play in
  real time). A batch it refuses raises `CellError` with the reason; the last one runs on.
- **It ends** with `servo_stop()`, `stop()`, an e-stop or protective stop, and **by itself 1 s after the last batch ran
  out** (or 1 s after `servo_start()` with no batch): your program stopped, crashed or lost the cell, the arm stops. While
  it runs, moves and freedrive are refused.
- **Timing**: the cell follows the targets at its own rate (`capabilities()["servo_rate_hz"]`: 125 Hz on a UR); the
  arm is about 0.1 s behind them (the robot's smoothing). Send the next batch before the last one runs out.
- **Not every robot has it**: `"servo" in capabilities()["commands"]` first.

A complete program, with its safety prompt:
[servo_wave.py](https://raw.githubusercontent.com/corentinplumet/cell-api/v0.4.0/examples/servo_wave.py). Someone at
the emergency stop, and small motions first.

## Recording demonstrations

The cell records your demonstrations for your team's training: you guide the arm (freedrive, the servo, moves), the
cell records the robot's state, the gripper's and every camera, and uploads each episode you keep within minutes.

```python
cell.freedrive(True)                          # guide the arm by hand
episode = cell.record_start("pick the red cube and put it in the box")
input("Enter when done: ")
print(cell.record_stop())                     # kept: uploaded for your team; record_stop(keep=False) deletes it
cell.freedrive(False)
print(cell.record_status())
```

- **`record_start(task)`**: `task` is what the demonstration does, in your words (your dataset's task; at most 1000
  characters). It answers once the recording runs (a few seconds: the cameras switch to their dataset size and rate),
  with the episode's id. Refused, with the reason, while an episode records, when a camera is too slow, the robot
  silent or the cell's disk short.
- **While it records**: everything the arm does, however it moves. Start when you're ready to move and stop when the
  task is done: the frames before and after are in the episode too.
- **`record_stop(keep=True, outcome=None, score=None)`**: ends the episode, kept for upload (its id, its length, where
  it goes); `keep=False` deletes it. `outcome` labels the demonstration `"success"` or `"failure"`, and `score` is a
  number from 0 to 1 (how well it went): both are stored with the episode for your training, and each is sent only
  when you give it. Jogging's gamepad sets the outcome too ([jogging](jogging.md)).
  An episode stops itself after 10 minutes (kept).
- **`record_status()`**: `{"recorder": ..., "uploads": ...}`: recording or not (the episode, its task, its seconds so
  far, the last one ended, the cell's free disk), the episodes waiting for upload, the one uploading, the last ones
  uploaded, the last upload error.
- **The cameras stay at their dataset size** (640 x 480 unless the organisers say otherwise) after an episode, so the
  next one starts at once and a policy sees the same frames: `image()` returns that size from then on.

A complete program: [record_freedrive.py](https://raw.githubusercontent.com/corentinplumet/cell-api/v0.4.0/examples/record_freedrive.py)
(freedrive on, Enter to start, Enter to stop and keep, `d` to discard). Someone at the emergency stop.

## Calibrating a camera

A camera's calibration (its lens, and where it is: fixed in the cell, or on the gripper) comes from a ChArUco board
the robot moves in front of it. `calibrate()` opens a window with the steps' buttons, the camera's view with the board
found on it, the step's state and the calibration's log; it returns when you close it (from version 0.5.0).

```python
cell.calibrate("cam2")                  # a camera fixed in the cell: the gripper holds the board
cell.calibrate("cam1", mount="tool")    # a camera on the gripper: the board lies flat on the table
```

1. **Live view ON**: the arm goes slack (freedrive) and the view shows the board as the camera sees it, and where to
   put it. Move the arm by hand until the view says the board is placed, then **Live view OFF**: the arm holds again.
2. **1. Plan main** (a few small moves along the camera's axes, then the poses, planned around where you left the
   arm), **2. Collect main** (the robot visits them, one image each), **3. Plan val**, **4. Collect val** (a smaller
   set, to check the result), without touching the board in between. Someone at the emergency stop.
3. **5. Solve**: each check OK or FAIL, then PASSED or FAILED. **6. Save** only after PASSED: it replaces the camera's
   calibration for everyone using the cell, from the cell's next start (the organisers').

**STOP** stops the running step, and the arm. The buttons you can't use at the moment are greyed: during the live
view, the steps that move the arm (hands may be on it); during a step, all but STOP and Live view OFF. Closing the
window ends the live view, and stops a running step once you say so. The camera's view needs the images extra
([Install](#install)); without it, the buttons, the state and the log work all the same.

The same steps without the window: `calibration_select(camera, mount)`, `calibration_live(camera, on)`,
`calibration_step(camera, step)`, `calibration_stop()`, `calibration_status()` and `calibration_image()`
([reference](reference.md)).

## When something goes wrong

Every refusal or failure raises **`CellError`** with the cell's reason. A refusal (a check before anything is sent)
moved nothing; a failure says what happened (stopped, short of the target, ...):

```python
try:
    cell.move_l([0.30, 0.10, 0.20, 0.0, 1.0, 0.0, 0.0], speed=0.05)
except CellError as e:
    print("not done:", e)   # e.g. "target: z -0.050 m outside 0.000 .. 0.600 m (the cell's workspace)"
```

- **A move blocks** until the arm has stopped (or failed). `stop()` from another thread works meanwhile:

    ```python
    import threading
    threading.Timer(2.0, cell.stop).start()   # stop it after 2 s
    cell.move_j(far_away, speed=0.1)          # raises CellError "stopped ..."
    ```

    With Ctrl-C, stop the arm yourself: `except KeyboardInterrupt: cell.stop()`.

- **A cell it can't reach** within 3 s (`connect_timeout_s`) gets nothing: `Unreachable` ("nothing sent"), so a move
  never runs later, when the cell comes back.
- **No answer**: a quick call (`state()`, `image()`, `stop()`, ...) in `timeout_s` (30 s), a move, a gripper motion
  or `enable()` in `move_timeout_s` (600 s), raises `NoAnswer` (a `CellError`): `Cell(..., timeout_s=5)` gives
  quicker errors without cutting moves short. A move or gripper motion left unanswered is **stopped** first, so the
  arm never goes on unseen.
- **The cell's limits**: a speed above the cell's limit is refused; a joint move ending outside the cell's joint
  ranges is refused; where the cell has a workspace box, a target outside it (and a linear move leaving it) is
  refused. A joint move's path isn't a straight line, so only its end is checked: keep joint moves to regions you
  know are clear.

| The message | What to do |
| --- | --- |
| `the cell at <address>:5560 isn't reachable: nothing sent` | the address, your laptop on the event's Wi-Fi, the cell started |
| `no answer from the cell at <address>:5560 in ... s` | the cell is reachable but didn't answer: ask the organisers |
| `wrong token` | your team's token, for this cell |
| `no robot node running` / `no robot state yet` | the cell's robot side isn't up: ask the organisers |
| `the robot node doesn't offer ...` | the cell was started without the teams' commands: ask the organisers |
| `... went away during ...` | the robot (or gripper) side restarted during your move: check the arm, then try again |
| `no gripper node on this cell` | this cell has no gripper, or the robot drives it (`gripper_*` then not available yet) |
| `<command> needs ...`, `... must be ...` | the call's arguments (see the table above) |
| `busy: ...` | 32 commands of yours are already running: wait for them |
