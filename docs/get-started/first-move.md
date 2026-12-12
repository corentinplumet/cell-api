# 4. Move the arm

Now the arm moves: the last joint, at the wrist, 5 degrees and back, slowly. Then the gripper opens and closes, and a
camera image is saved. Nothing moves until you type `go`.

## Before you start

!!! danger "Every time"
    - [ ] **Someone stands at the robot's emergency stop** and is ready to press it.
    - [ ] **The space around the arm is clear**: no people, no loose objects.
    - [ ] **You know how to stop the arm**: Ctrl-C in the example below stops it; in your own programs, `cell.stop()`
      does.

## Run the first example

You downloaded `first_steps.py` in [step 2](install.md#get-the-example-programs). With your token set as in
[step 3](talk-to-the-cell.md#keep-your-token-out-of-your-code), and the cell's address in place of `10.0.0.20`:

=== "Windows"

    ```powershell
    python first_steps.py --host 10.0.0.20 --token $env:CELL_TOKEN
    ```

=== "macOS"

    ```bash
    python first_steps.py --host 10.0.0.20 --token "$CELL_TOKEN"
    ```

=== "Linux"

    ```bash
    python first_steps.py --host 10.0.0.20 --token "$CELL_TOKEN"
    ```

What it does, in order:

1. **It prints** the robot's type, its joints and the calls it takes; the joint angles in degrees, the mode, and
   where the tool is.
2. **It asks before moving the arm.** It shows which joint will move and from what angle to what angle, then waits:
   type `go` and Enter to move. Anything else skips the move.
3. **It moves** that joint (the last one, at the wrist, by default: the arm stays where it is) 5° out and back, at
   0.1 rad/s. **Ctrl-C during the move stops the arm.**
4. **It asks before moving the gripper**: it shows how wide the gripper is, then a second `go` opens and closes it
   (it lets go of what it holds). On a cell without a gripper, it prints why it can't.
5. **It saves an image** from the camera `cam1` as `cam1.jpg` in the current folder.

**It worked** if the joint went out and back, the gripper opened and closed, and `cam1.jpg` shows the cell.

You can change what it does:

| Option | What | Default |
| --- | --- | --- |
| `--joint` | which joint moves: 1 is the first | the last one |
| `--delta` | how far it moves, in degrees (at most 10) | 5 |
| `--speed` | how fast, in rad/s | 0.1 |
| `--camera` | the camera to save an image of | `cam1` |
| `--port` | the gateway's port | 5560 |

For example, the sixth joint, 5° the other way, and an image from `cam2`:
`python first_steps.py --host 10.0.0.20 --token ... --joint 6 --delta -5 --camera cam2`.

## The same move in your own code

```python
import math
import os

from cell_api import Cell, CellError

cell = Cell("10.0.0.20", os.environ["CELL_TOKEN"])

start = cell.state()["position"]          # the joint angles now (rad)
target = list(start)
target[0] += math.radians(5)              # the first joint, 5 degrees further

try:
    print(cell.move_j(target, speed=0.1))  # waits until the arm has stopped
    print(cell.move_j(start, speed=0.1))   # and back
except KeyboardInterrupt:
    print(cell.stop())                     # Ctrl-C: stop the arm, not only this program
except CellError as e:
    print("not done:", e)                  # refused or failed, with the cell's reason
```

Three things to remember from it:

- **A move waits.** `move_j` returns only once the arm has stopped, with the cell's message.
- **Ctrl-C stops your program, not the arm.** Without the `except KeyboardInterrupt` and its `cell.stop()`, the arm
  would finish the move on its own.
- **Every refusal is a `CellError` with the reason.** A refused command moved nothing: the cell checks speed, joint
  limits and workspace *before* sending anything to the robot.

## You're set up

You've connected, installed, read the robot and moved it. Where to go next depends on your project:

| I want to... | Read |
| --- | --- |
| understand the units, the joint order and the pose format | [Units and conventions](../conventions.md) |
| move to joint angles or to tool poses, stop, recover | [Moving the arm](../moving.md) |
| grip things | [The gripper](../gripper.md) |
| feed camera images to my code | [The cameras](../cameras.md) |
| drive the arm from a policy or a teleoperation device | [Streaming motion (the servo)](../servo.md) |
| record demonstrations for training | [Recording demonstrations](../recording.md) |
| drive the arm by hand with a gamepad or SpaceMouse | [Jogging with a controller](../jogging.md) |
