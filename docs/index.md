# cell_api

**Program a hackathon cell's robot arm, gripper and cameras from your own laptop, in Python.**

Every cell has a small computer next to the robot that runs a program called the **gateway**. `cell_api` is the
Python client that talks to that gateway over the network. Your program calls `cell.move_j(...)`, and the gateway
drives the robot for you.

- **No ROS, no SSH, no login on the robot.** You need Python 3.10+, the cell's address and your team's token.
- **The same calls on every robot.** Whatever the robot's brand, it answers the same `Cell` methods; each cell tells
  you which of them it supports.

```mermaid
flowchart LR
    laptop["Your laptop<br/>your Python program + cell_api"]
    gateway["The cell's computer<br/>the gateway, port 5560"]
    laptop -- "Wi-Fi or cable<br/>+ your team's token" --> gateway
    gateway --> robot["Robot arm"]
    gateway --> gripper["Gripper"]
    gateway --> cameras["Cameras"]
```

## New here? Follow Get started

Four short steps take you from a fresh laptop to moving the arm. Each step ends with a check, so you know it worked
before going on.

| Step | What you do | Does the arm move? |
| --- | --- | --- |
| [1. Connect your laptop](get-started/connect.md) | put your laptop on the cell's network and check you can reach it | no |
| [2. Install cell_api](get-started/install.md) | install the client with one `pip` command | no |
| [3. Talk to the cell](get-started/talk-to-the-cell.md) | ask the robot what it is and where it is, then check every part of the cell | no |
| [4. Move the arm](get-started/first-move.md) | move the wrist 5° and back, use the gripper, save a camera image | **yes** |

## From your first call to a policy

The path most teams follow, and the example program for each step (they aren't installed by pip:
[download them](get-started/install.md#get-the-example-programs)):

| | Step | Example |
| --- | --- | --- |
| 1 | [connect](get-started/connect.md), then [check your cell](get-started/talk-to-the-cell.md#check-every-part-of-your-cell): it moves nothing | `check_cell.py` |
| 2 | [your first motion](get-started/first-move.md) | `first_steps.py` |
| 3 | [record demonstrations](recording.md), by hand or [with a gamepad](jogging.md) | `record_freedrive.py` |
| 4 | [get your episodes](episodes.md) and read them as arrays | `read_episode.py` |
| 5 | train, then [run your policy](policy.md) on the cell | `policy_loop.py` |

## Already set up? Find what you need

| I want to... | Read |
| --- | --- |
| know the units, the joint order and the pose format | [Units and conventions](conventions.md) |
| move the arm to joint angles or to a tool pose | [Moving the arm](moving.md) |
| open, close or grip with the gripper | [The gripper](gripper.md) |
| get camera images, as JPEG or as a NumPy array | [The cameras](cameras.md) |
| drive the arm continuously from a policy or a teleoperation device | [Streaming motion (the servo)](servo.md) |
| record demonstrations for training | [Recording demonstrations](recording.md) |
| download my recorded episodes and read them in Python | [Getting your episodes](episodes.md) |
| run my trained policy on the cell | [Running a policy](policy.md) |
| drive the arm by hand with a gamepad or a SpaceMouse | [Jogging with a controller](jogging.md) |
| calibrate a camera | [Calibrating a camera](calibration.md) |
| understand an error message | [Troubleshooting](troubleshooting.md) |
| look up one call's exact arguments | [Reference](reference.md) |

## Safety rules

!!! danger "Read these before your program moves the arm"
    - **Someone stands at the cell's emergency stop** the first time you run a program, and every time your program
      moves the arm in a new way.
    - **Start slow and small**: `speed=0.1`, a few degrees or centimetres at a time.
    - **`cell.stop()` stops the arm at any time.** Pressing Ctrl-C only stops *your program*, not the arm: catch it and
      call `cell.stop()` ([how](moving.md#stopping-the-arm)).
    - **The cell checks where a joint move ends, not the path it takes.** Keep joint moves in regions you know are
      clear.
    - **Your team's token is the key to the robot.** Keep it inside your team: never in a group chat or a git
      repository.
