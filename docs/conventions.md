# Units and conventions

The same rules hold on every robot and in every call.

## Units

**SI everywhere**: radians, metres, seconds, newtons.

| Quantity | Unit |
| --- | --- |
| joint angles | rad |
| joint speeds | rad/s |
| tool positions | m |
| tool speeds | m/s |
| forces | N |
| torques (joint efforts) | N·m |
| times, durations | s |

Thinking in degrees? `math.radians(5)` and `math.degrees(q)` convert.

## Joints

Every list of joint values, sent or received, is in the order of `capabilities()["joint_names"]`: 6 values on a UR,
7 on a Franka. `position[0]` is the first joint (the base), `position[-1]` the last (the wrist).

## Poses

A tool pose is a list of 7 numbers, `[x, y, z, qx, qy, qz, qw]`:

- `x, y, z`: the tool's position in metres, in the **robot's base frame**;
- `qx, qy, qz, qw`: its orientation as a unit quaternion, in the order **x, y, z, w** (w last).

The simplest way to get a valid orientation is to keep the one the tool has now and change only the position:

```python
pose = cell.state()["tcp_pose"]
pose[2] += 0.05                        # 5 cm up, same orientation
cell.move_l(pose, speed=0.05)
```

From roll, pitch and yaw, with SciPy (`pip install scipy`), whose quaternions are in the same x, y, z, w order:

```python
from scipy.spatial.transform import Rotation

qx, qy, qz, qw = Rotation.from_euler("xyz", [roll, pitch, yaw]).as_quat()
```

## Missing values

- **Nothing measured is `NaN`**, never a made-up value. Test it with `math.isnan(v)`. Which fields a robot measures:
  `capabilities()["measured"]`.
- **A joint without limits** has `-inf` and `inf` as its range.

## Time

- `stamp`: when the sample was taken, on the cell's own clock (seconds). Use it to compare samples with each other,
  not with your laptop's clock.
- `age_s`: how old the sample was when the cell answered, in seconds.

## What `capabilities()` tells you

What the robot is and can do. It doesn't change while the cell runs: read it once.

| Field | What |
| --- | --- |
| `robot` | the robot's type |
| `joint_names` | its joints, in the order of every joint list |
| `joint_min`, `joint_max` | each joint's range (rad) |
| `joint_velocity_max` | each joint's top speed (rad/s) |
| `commands` | the calls this robot accepts: check before using one |
| `outputs` | the digital outputs [`set_output()`](moving.md#digital-outputs) can switch |
| `measured` | which fields of `state()` this robot measures (the others are `NaN`) |
| `state_rate_hz` | how often the cell samples the robot's state |
| `servo_rate_hz` | with the [servo](servo.md): how often the cell sends targets to the robot |

## What `state()` tells you

The latest sample of the robot. Call it again for a fresh one.

| Field | What |
| --- | --- |
| `position` | the joint angles (rad) |
| `velocity` | the joint speeds (rad/s) |
| `effort` | the joint torques (N·m) |
| `tcp_pose` | the tool's pose, `[x, y, z, qx, qy, qz, qw]` |
| `tcp_twist` | the tool's velocity |
| `wrench` | the force and torque at the tool |
| `mode` | `"ready"`, `"disabled"`, `"freedrive"`, `"paused"`, `"protective_stop"`, `"emergency_stop"`, `"error"` or `"unknown"` ([what to do in each](get-started/talk-to-the-cell.md#if-the-mode-isnt-ready)) |
| `moving` | whether the arm is moving |
| `speed_scaling` | how much the robot's own speed setting slows it (its pendant's speed slider, on robots that have one) |
| `digital_in`, `digital_out` | the digital inputs and outputs, as one number: bit *i* is input or output *i* |
| `extras` | anything else this robot reports |
| `stamp`, `age_s` | see [Time](#time) |

Reading one digital input: `bool(state["digital_in"] >> 3 & 1)` is input 3.
