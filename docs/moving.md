# Moving the arm

!!! warning "Safety"
    Someone at the emergency stop the first time and every time your program moves the arm in a new way. Start with
    `speed=0.1` and small moves.

## Before you move

1. **Check what this robot accepts**: `cell.capabilities()["commands"]`. Robots differ: some take only a few of the
   calls below. A call the robot doesn't support is refused, with the reason.
2. **Check the mode is `ready`**: `cell.state()["mode"]`. If it isn't,
   [here's what to do](get-started/talk-to-the-cell.md#if-the-mode-isnt-ready).

## Three ways to move

Each move is one planned motion. **The call waits until the arm has stopped**, then returns the cell's message.

### To joint angles: `move_j`

```python
cell.move_j([0.0, -1.57, 1.57, -1.57, -1.57, 0.0], speed=0.2)
```

- `joints`: one angle per joint (rad), in [`joint_names`](conventions.md#joints) order.
- The joints move together, in a straight line *in joint space*: the tool's path in space is a curve.
- `speed` in rad/s, `acceleration` in rad/s²; `0` (the default) means the cell's default.

### The tool in a straight line: `move_l`

```python
pose = cell.state()["tcp_pose"]
pose[0] += 0.10                         # 10 cm along the base's x
cell.move_l(pose, speed=0.05)
```

- `pose`: `[x, y, z, qx, qy, qz, qw]` ([poses](conventions.md#poses)), in the robot's base frame.
- `speed` in m/s, `acceleration` in m/s²; `0` means the cell's default.

### The tool along an arc: `move_c`

```python
cell.move_c(via, pose, speed=0.05)
```

The tool goes from where it is, through `via`, to `pose` (both poses as above). `speed` and `acceleration` as for
`move_l`.

## What the cell checks

The cell checks every move **before** anything is sent to the robot. A refused move raises `CellError` with the
reason, and nothing moved.

- **Speed**: a speed above the cell's limit is refused.
- **Joint ranges**: a joint move ending outside the cell's joint ranges is refused.
- **Workspace**: where the cell has a workspace box, a target outside it is refused, and so is a linear move that
  would leave it.

!!! warning "A joint move's path isn't checked"
    A joint move's path isn't a straight line, so only where it *ends* is checked. Keep joint moves to regions you
    know are clear.

## Stopping the arm

`cell.stop()` stops the arm at any time. A move that was running ends with `CellError("stopped ...")`.

Since a move waits until the arm has stopped, call `stop()` **from another thread**:

```python
import threading

threading.Timer(2.0, cell.stop).start()   # stop the arm in 2 s
cell.move_j(far_away, speed=0.1)          # raises CellError "stopped ..."
```

**Ctrl-C stops your program, not the arm.** The move goes on unless you stop it:

```python
try:
    cell.move_j(target, speed=0.1)
except KeyboardInterrupt:
    cell.stop()
```

## Power, protective stops and hand guiding

| Call | What it does |
| --- | --- |
| `cell.enable()` | powers the arm and releases its brakes (`enable(False)`: off) |
| `cell.recover()` | clears a **protective stop**, once the arm is clear. Never an emergency stop: only the people at the cell release that |
| `cell.freedrive(True)` | the arm goes slack and can be guided by hand. **Hold it.** `freedrive(False)`: it holds its position again |

While freedrive is on, moves are refused.

## Digital outputs

`cell.set_output(name, value)` switches one of the cell's digital outputs on (`True`) or off (`False`). The names
this cell offers are in `capabilities()["outputs"]`. The state of every input and output is in `state()`
([`digital_in`, `digital_out`](conventions.md#what-state-tells-you)).

## Driving the arm another way

- **From a policy or a teleoperation device**, at a high rate, without waiting for each move:
  [Streaming motion (the servo)](servo.md).
- **By hand, with a gamepad or a SpaceMouse**: [Jogging with a controller](jogging.md).
