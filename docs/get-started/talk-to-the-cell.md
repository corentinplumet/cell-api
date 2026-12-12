# 3. Talk to the cell

Your first program asks the cell two questions: *what robot are you?* and *where are you now?* Nothing moves.

## Keep your token out of your code

Your team's token is the key to the robot. Rather than pasting it into your files (where it ends up in git, in a
screenshot or in a chat), put it in an environment variable of your terminal:

=== "Windows"

    ```powershell
    $env:CELL_TOKEN = "paste-your-team-token-here"
    ```

=== "macOS"

    ```bash
    export CELL_TOKEN="paste-your-team-token-here"
    ```

=== "Linux"

    ```bash
    export CELL_TOKEN="paste-your-team-token-here"
    ```

This lasts until you close the terminal: set it again in each new one.

## The program

Save this as `hello_cell.py` in your project folder, with the cell's address in place of `10.0.0.20`:

```python
import os

from cell_api import Cell

cell = Cell("10.0.0.20", os.environ["CELL_TOKEN"])   # the cell's address, your team's token

caps = cell.capabilities()          # what this robot is and can do: doesn't change
print("robot:   ", caps["robot"])
print("joints:  ", caps["joint_names"])
print("commands:", caps["commands"])

state = cell.state()                # where the robot is now: a fresh sample at each call
print("mode:    ", state["mode"])
print("position:", state["position"])        # one angle per joint, in radians
print("tool at: ", state["tcp_pose"][:3])    # x, y, z of the tool, in metres
```

Run it:

```bash
python hello_cell.py
```

## What you should see

- **robot**: the robot's type.
- **joints**: the names of its joints, 6 on a UR, 7 on a Franka. Every list of joint values you send or receive is
  in this order.
- **commands**: the calls this robot accepts. Robots differ: check here before using a call.
- **mode**: what the robot is doing. `ready` means it can take moves; the other modes are below.
- **position**: one number per joint, the angles in radians.
- **tool at**: where the tool is, in metres, in the robot's base frame.

**It worked** if you see the joint names and as many joint angles. You are talking to the cell.

## If the mode isn't `ready`

| mode | What it means | What to do |
| --- | --- | --- |
| `ready` | the robot takes moves | nothing: go on |
| `disabled` | the robot is off or its brakes are on | `cell.enable()` powers it and releases the brakes |
| `freedrive` | the arm is in hand-guiding mode | `cell.freedrive(False)` makes it hold its position again |
| `protective_stop` | the robot stopped itself (a collision, a limit) | check the arm is clear, then `cell.recover()` |
| `emergency_stop` | someone pressed the emergency stop | the people at the cell release it; your program can't |
| `paused`, `error`, `unknown` | something on the robot's side | ask the people at the cell, or the organisers |

## If it fails

Every problem comes back as an error with the cell's reason in it. The ones you may meet now:

| The message | What to do |
| --- | --- |
| `the cell at ... isn't reachable: nothing sent` | your laptop doesn't reach the cell: go back to [1. Connect your laptop](connect.md#check-that-you-reach-the-cell) |
| `wrong token` | copy your team's token again, for this cell |
| `KeyError: 'CELL_TOKEN'` | the token isn't set in this terminal: [set it](#keep-your-token-out-of-your-code) |
| `no robot state yet`, `no robot node running` | the robot's side of the cell isn't up: ask the organisers |

All the messages: [Troubleshooting](../troubleshooting.md).

## Check every part of your cell

`hello_cell.py` checked the robot. `check_cell.py`, which you downloaded in
[step 2](install.md#get-the-example-programs), checks everything the cell has, one line per part: the robot and its
mode, the commands it takes, the gripper, each camera, the recording, jogging. A part that isn't ready says what to do,
or what to tell the organisers. **It moves nothing.**

=== "Windows"

    ```powershell
    python check_cell.py --host 10.0.0.20 --token $env:CELL_TOKEN
    ```

=== "macOS"

    ```bash
    python check_cell.py --host 10.0.0.20 --token "$CELL_TOKEN"
    ```

=== "Linux"

    ```bash
    python check_cell.py --host 10.0.0.20 --token "$CELL_TOKEN"
    ```

- `--cameras cam1 cam2 cam3`: the cameras to check (`cam1 cam2` by default). The cell doesn't list its cameras: the
  organisers tell you their names.
- `--save`: keeps each camera's image as `<camera>.jpg`, to see what it sees.

Run it again whenever something stops answering.

## Learn more

- What every field of `capabilities()` and `state()` means, and the units: [Units and conventions](../conventions.md).
- What `cell.capabilities()` and `cell.state()` return exactly: [Reference](../reference.md).

## Next

You can read the robot. Next: [4. Move the arm](first-move.md).
