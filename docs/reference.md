# Reference

## All calls at a glance

Every call is a method of `Cell`. Calls marked *waits* return only once the arm (or gripper, or recording) is done.

| Call | What it does | Returns | Guide |
| --- | --- | --- | --- |
| `Cell(host, token)` | the cell at this address, with your team's token; nothing is sent yet | a `Cell` | [Talk to the cell](get-started/talk-to-the-cell.md) |
| **The robot** | | | |
| `capabilities()` | what this robot is and can do | dict | [Conventions](conventions.md#what-capabilities-tells-you) |
| `state()` | the robot's latest sample | dict | [Conventions](conventions.md#what-state-tells-you) |
| `move_j(joints, speed=0, acceleration=0)` | *waits*: to these joint angles (rad) | message | [Moving](moving.md#to-joint-angles-move_j) |
| `move_l(pose, speed=0, acceleration=0)` | *waits*: the tool in a straight line to `pose` | message | [Moving](moving.md#the-tool-in-a-straight-line-move_l) |
| `move_c(via, pose, speed=0, acceleration=0)` | *waits*: the tool along an arc through `via` to `pose` | message | [Moving](moving.md#the-tool-along-an-arc-move_c) |
| `stop()` | stops the arm at once | message | [Moving](moving.md#stopping-the-arm) |
| `enable(on=True)` | *waits*: power and brakes on (or off) | message | [Moving](moving.md#power-protective-stops-and-hand-guiding) |
| `recover()` | clears a protective stop | message | [Moving](moving.md#power-protective-stops-and-hand-guiding) |
| `freedrive(on)` | the arm guided by hand (`True`), or holding again (`False`) | message | [Moving](moving.md#power-protective-stops-and-hand-guiding) |
| `set_output(name, value)` | a digital output on or off | message | [Moving](moving.md#digital-outputs) |
| **The gripper** | | | |
| `gripper_state()` | `width` (m), `busy`, `grip_detected`, ... | dict | [Gripper](gripper.md#reading-the-gripper) |
| `gripper_open()`, `gripper_close()` | *waits*: opens or closes | message | [Gripper](gripper.md) |
| `gripper_move(width, force)` | *waits*: to `width` (m) with at most `force` (N); a two-position gripper only opens or closes | `{"width", "holding", "reached_goal"}` | [Gripper](gripper.md#two-kinds-of-gripper) |
| `gripper_stop()` | stops the gripper | message | [Gripper](gripper.md) |
| **The cameras** | | | |
| `image(camera)` | the camera's latest frame (`"cam1"`, ...): its full frame, or a smaller one once the cell has recorded | JPEG bytes | [Cameras](cameras.md#the-images-size) |
| `image_array(camera)` | the same, decoded (needs the images extra) | BGR NumPy array | [Cameras](cameras.md#one-image-as-an-array) |
| **Streaming motion** | | | |
| `servo_start()`, `servo(times, positions)`, `servo_stop()` | the arm following batches of timed joint targets | message | [Servo](servo.md) |
| **Recording** | | | |
| `record_start(task)` | *waits*: starts recording an episode | the episode's id | [Recording](recording.md) |
| `record_stop(keep=True, outcome=None, score=None)` | *waits*: ends the episode, kept or deleted | message | [Recording](recording.md#stopping-record_stopkeeptrue-outcomenone-scorenone) |
| `record_status()` | the recorder and the uploads (where your episodes are stored) | dict | [Recording](recording.md#following-the-recordings-record_status), [Episodes](episodes.md#2-find-where-your-episodes-are) |
| **Jogging** | | | |
| `jog_start(gripper_force=None)`, `jog_stop()`, `jog_status()` | a gamepad or SpaceMouse on the cell drives the arm | message, message, dict | [Jogging](jogging.md) |
| **Calibration** (0.5.0+) | | | |
| `calibrate(camera, mount=None)` | opens the calibration window | the last progress | [Calibration](calibration.md) |
| `calibration_select`, `calibration_live`, `calibration_step`, `calibration_stop`, `calibration_status`, `calibration_image` | the same steps without the window | | [Calibration](calibration.md#without-the-window) |

## The client

::: cell_api.Cell

## Errors

::: cell_api.CellError

::: cell_api.NoAnswer

::: cell_api.Unreachable

## The wire protocol

What travels between `Cell` and the cell's gateway. You don't need it to use the client.

::: cell_api.protocol
    options:
      members:
        - PORT
        - COMMANDS
        - CALIBRATION_STEPS
        - MOUNTS
        - request
        - parse_request
        - reply
        - parse_reply
        - ProtocolError
