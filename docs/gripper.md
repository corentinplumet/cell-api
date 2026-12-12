# The gripper

The gripper calls work on cells whose gripper the cell drives. Otherwise they are refused with the reason,
`no gripper node on this cell`: the cell has no gripper, or its gripper is wired to the robot, and the gripper calls
aren't available for it yet.

## Open, close, grip

```python
cell.gripper_open()                         # fully open
cell.gripper_close()                        # closes until it holds a part, or fully
result = cell.gripper_move(0.02, 20)        # to 2 cm wide, pushing with at most 20 N
print(result["holding"])                    # True if it holds something
```

Each call **waits until the gripper has stopped**, like a move of the arm.

| Call | What it does | Returns |
| --- | --- | --- |
| `gripper_open()` | opens fully | the cell's message |
| `gripper_close()` | closes, on a part or fully | the cell's message |
| `gripper_move(width, force)` | goes to `width` (m), with at most `force` (N) | `{"width", "holding", "reached_goal"}` |
| `gripper_stop()` | stops where it is | the cell's message |

## Two kinds of gripper

- **Most grippers** go to the `width` asked, with at most the `force` asked.
- **A two-position gripper** (the SCHUNK EGP-C, the Zimmer GEP2000) only opens or closes. `gripper_move(0, force)`
  closes it, any other width opens it fully, and the force asked changes nothing. Its `gripper_state()["width"]` is
  its open or its closed width at an end, and `NaN` anywhere else (`math.isnan`); `grip_detected` says it closed on a
  part.

The organisers tell your team which kind your cell has.

## Reading the gripper

```python
g = cell.gripper_state()
print(g["width"], g["busy"], g["grip_detected"])
```

| Field | What |
| --- | --- |
| `width` | the opening (m) |
| `busy` | whether it is moving |
| `grip_detected` | whether it holds something |
| `stamp` | when the sample was taken (s, the cell's clock) |

Some grippers report more fields.

## Picking a part

```python
cell.gripper_open()
cell.move_l(above_part, speed=0.05)
cell.move_l(at_part, speed=0.02)
if cell.gripper_move(0.0, 20)["holding"]:   # close with 20 N at most
    cell.move_l(above_part, speed=0.05)
else:
    print("missed the part")
```
