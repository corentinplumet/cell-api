# Jogging with a controller

Jogging lets a person drive the arm by hand with a **gamepad** (a DualShock 3) or a **SpaceMouse** plugged into the
cell's own computer, not into your laptop. Your laptop turns jogging on and off and sets the grip force.

## Turning it on and off

```python
cell.jog_start()                    # the gripper's own grip force (20 N today)
cell.jog_start(gripper_force=40)    # or a force in newtons
print(cell.jog_status())            # whether the cell is jogging, the device, the speed, the grip force
cell.jog_stop()                     # the arm stops; your program drives it again
```

- **`jog_start(gripper_force=None)`** turns jogging on. `gripper_force` is the grip's force in newtons; left out, the
  gripper uses its own default (20 N today). Refused, with the reason, when no device is plugged in, the robot is busy,
  or it doesn't support jogging.
- **`jog_stop()`** turns jogging off; the arm stops.
- **`jog_status()`** returns what the cell reports about jogging, as a dict.
- **While jogging**, moves, the servo and freedrive from your laptop are refused until `jog_stop()`. `stop()` ends
  jogging too.

!!! danger "Safety"
    - Someone at the emergency stop, and small motions first.
    - **Nothing checks for collisions while jogging**, on any cell: the arm goes where the controller sends it.
    - Unplugging the controller stops the motion. A frozen controller (a stuck input) is stopped with `cell.stop()` or
      the robot's emergency stop.

## Which way is forward

Pushing forward moves the tool along the robot base's **+x**. Stand so that +x points away from you, and the
controls feel natural.

## The DualShock 3

Press the **PS** button once after plugging it in.

| Control | What it does |
| --- | --- |
| left stick | moves the tool: forward is the base's +x (away from you), left is +y; back and right the opposite |
| L3 (press the left stick) | down |
| L1 + L3 | up |
| right stick | tilts the tool |
| R3, or L1 + R3 | turns the tool (yaw), one way or the other |
| Cross | slow / fast. It starts slow: 3 cm/s and 10°/s; fast is 10 cm/s and 30°/s |
| Circle | the gripper: open / close |
| Start | starts an episode with the last task given to `record_start(task)` on this cell; pressed again, keeps it as a success |
| Select | keeps the episode as a failure |

## The SpaceMouse

| Control | What it does |
| --- | --- |
| the puck | moves and turns the tool |
| button 1 | cycles translate / rotate / both |
| button 2 | the gripper: open / close |

The SpaceMouse jogs at the slow speed only.

## Jogging and recording

Jogging goes well with [recording demonstrations](recording.md): the person at the gamepad starts and ends each
episode with **Start** and **Select**, and the outcome (success or failure) is stored with it.

**Start reuses the last task** given to `record_start(task)` on this cell. So before the first Start, give the task
from your laptop once:

```python
cell.record_start("pick the red cube and put it in the box")   # records an episode, like any other
cell.record_stop(keep=False)                                    # discard it (or keep it: it's a real episode)
cell.jog_start()
# from now on: Start on the gamepad records an episode with that task
```

Without a task given first, the cell refuses Start with `no task yet: record_start(task) once from the laptop`.
Discarding an episode is from the laptop only: `record_stop(keep=False)`.
