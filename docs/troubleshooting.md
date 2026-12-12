# Troubleshooting

## How errors work

Every refusal or failure raises **`CellError`** with the cell's reason in its message:

- **a refusal** is a check before anything was sent to the robot: **nothing moved**;
- **a failure** says what happened: stopped, short of the target, ...

```python
from cell_api import CellError

try:
    cell.move_l([0.30, 0.10, 0.20, 0.0, 1.0, 0.0, 0.0], speed=0.05)
except CellError as e:
    print("not done:", e)   # e.g. "target: z -0.050 m outside 0.000 .. 0.600 m (the cell's workspace)"
```

Two kinds of `CellError` are about the network, and you can catch them apart:

| Error | When | Was anything sent? |
| --- | --- | --- |
| `Unreachable` | the cell couldn't be reached within 3 s | **no**: a move never runs later, when the cell comes back |
| `NoAnswer` | the cell was reached but didn't answer in time | yes: a move or a gripper motion left unanswered is **stopped** first, so the arm never goes on unseen |

`Unreachable` is a kind of `NoAnswer`, which is a kind of `CellError`: `except CellError` catches all three.

## Timeouts

| Setting | Default | For |
| --- | --- | --- |
| `connect_timeout_s` | 3 s | reaching the cell, before anything is sent |
| `timeout_s` | 30 s | a quick call's answer: `state()`, `image()`, `stop()`, ... |
| `move_timeout_s` | 600 s | a move, a gripper motion, `enable()`, `record_start()`, `record_stop()`: they answer when done |

Set them when you create the `Cell`. For example, `Cell(host, token, timeout_s=5)` gives quicker errors on quick
calls without cutting moves short.

## The messages and what to do

| The message | What it means | What to do |
| --- | --- | --- |
| `the cell at <address>:5560 isn't reachable: nothing sent` | your laptop doesn't reach the cell | [check that you reach the cell](get-started/connect.md#check-that-you-reach-the-cell): the address, your laptop on the cell's network, the cell started |
| `no answer from the cell at <address>:5560 in ... s` | the cell is reachable but didn't answer | ask the organisers |
| `wrong token` | the token doesn't open this cell | your team's token, for this cell |
| `no robot node running`, `no robot state yet`, `no capabilities yet` | the robot's side of the cell isn't up, or the robot is off | ask the organisers |
| `the robot node doesn't offer ...` | the cell was started without the teams' calls | ask the organisers |
| `... went away during ...` | the robot (or gripper) side restarted during your move | check the arm, then try again |
| `no gripper node on this cell` | the cell has no gripper, or its gripper is wired to the robot | the gripper calls aren't available on this cell |
| `<command> needs ...`, `... must be ...` | a call's arguments are wrong | the call's arguments in the [Reference](reference.md) |
| `refused: ...` | the cell refused a command, and says why (too fast, freedrive on, protective stop, ...) | read the reason and fix the command |
| `stopped ...` | the move was stopped, by `stop()` or on the robot's side | check the arm and its [mode](get-started/talk-to-the-cell.md#if-the-mode-isnt-ready) |
| `busy: ...` | 32 of your commands are already running | wait for them to finish |
| `no task yet: record_start(task) once from the laptop` | the gamepad's Start has no task to record | [give a task from your laptop](jogging.md#jogging-and-recording) |

## Network problems

| What you see | What to do |
| --- | --- |
| it worked, then stopped after you joined another Wi-Fi | that Wi-Fi uses the same addresses as the cell's network: turn your Wi-Fi off while you work on the cell |
| your cable adapter has an address starting with `169.254.` | your laptop has no address on the cable: [give it its address](get-started/connect.md#give-your-laptop-its-address) |
| Windows: `PingSucceeded : True` but `TcpTestSucceeded : False` | the network works but the gateway isn't running: ask the organisers |

## Still stuck?

Ask the organisers, with the full error message and what your program was doing.
