# Streaming motion (the servo)

`move_j` and the other moves are one planned motion each, and your program waits for each one. A **policy** (a model
choosing the next motion from the cameras) or a **teleoperation device** needs something else: to keep telling the arm
where to be next, without waiting. That is the servo.

## How it works

You send **batches of timed joint targets**: "in 0.05 s be here, in 0.10 s there, ...". Each new batch replaces what
was left of the previous one, and the arm follows the targets smoothly.

```mermaid
sequenceDiagram
    participant P as Your program
    participant C as The cell
    P->>C: servo_start()
    Note over C: the arm holds where it is
    loop every 0.1 s
        P->>C: servo(times, positions) for the next second
        Note over C: replaces the rest of the last batch
    end
    P->>C: servo_stop()
    Note over C: the arm stops where it is
```

## An example

The last joint waves ±5° around where it is, one wave every 5 s, for 10 s:

```python
import math
import time

if "servo" not in cell.capabilities()["commands"]:
    raise SystemExit("this robot has no servo")

cell.servo_start()                                    # the arm holds where it is
start = cell.state()["position"]
times = [0.05 * (k + 1) for k in range(20)]           # 20 points: the next second
began = time.monotonic()
try:
    while (now := time.monotonic() - began) < 10.0:
        wave = [list(start) for _ in times]
        for t, q in zip(times, wave):
            q[-1] += math.radians(5) * math.sin(2 * math.pi * (now + t) / 5.0)
        cell.servo(times, wave)                       # a new batch every 0.1 s
        time.sleep(0.1)
finally:
    cell.servo_stop()                                 # the arm stops where it is
```

For a trained policy in place of the wave: [Running a policy](policy.md). A complete program, with its safety prompt
and options:
[servo_wave.py](https://raw.githubusercontent.com/corentinplumet/cell-api/main/examples/servo_wave.py).

!!! warning "Safety"
    Someone at the emergency stop, and small motions first.

## The rules

**A batch**

- `times`: seconds from when the batch reaches the cell. Increasing, at most 3 s ahead, at most 1000 of them.
- `positions`: one joint list per time (rad, in [`joint_names`](conventions.md#joints) order), inside the joint
  ranges.
- After a batch's last point, the arm holds there.

**What the cell enforces**

- At most 0.5 rad/s per joint, and a capped acceleration.
- The target the cell sends the robot is never more than 0.1 rad from where the arm is. An arm slowed by its
  pendant's speed slider waits for it; the batches still play in real time.
- A batch it refuses raises `CellError` with the reason, and the previous batch runs on.

**How the servo ends**

- `servo_stop()`, `stop()`, an emergency stop or a protective stop.
- **By itself, 1 s after the last batch ran out** (or 1 s after `servo_start()` with no batch). So if your program
  stops, crashes or loses the network, the arm stops.
- While the servo runs, moves and freedrive are refused.

**Timing**

- The cell sends targets to the robot at its own rate: `capabilities()["servo_rate_hz"]` (125 Hz on a UR).
- The arm runs about 0.1 s behind the targets (the robot's smoothing).
- **Send the next batch before the last one runs out.** A batch covering the next second, sent every 0.1 s, as above,
  leaves a margin.

**Not every robot has it**: check `"servo" in cell.capabilities()["commands"]` first.
