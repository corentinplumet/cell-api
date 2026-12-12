# Running a policy

A trained policy runs on your side (your laptop, or a GPU machine it talks to). Your program reads the cell, asks the
policy for the next joint targets, and sends them to [the servo](servo.md), again and again.

!!! warning "Safety"
    Someone at the emergency stop, and small motions first. Hold every target near where the arm started until your
    policy behaves: the cell caps the speed and refuses a batch outside the joint ranges, but it doesn't know what
    your policy meant to do.

## The loop

```python
import time

cell.servo_start()
while running:
    began = time.monotonic()
    observation = {
        "position": cell.state()["position"],
        "gripper": cell.gripper_state()["width"],
        "cam1": as_recorded(cell.image_array("cam1")),    # BGR, at your dataset's size (below)
    }
    targets = policy(observation)                     # joint lists (rad), STEP_S apart, from the observation on
    late = time.monotonic() - began                   # reading the cell and the policy took this long
    ahead = [(k + 1) * STEP_S - late for k in range(len(targets))]
    batch = [(t, q) for t, q in zip(ahead, targets) if t > 0.02]    # the targets already due are dropped
    if batch:
        cell.servo([t for t, _ in batch], [q for _, q in batch])
cell.servo_stop()
```

## What to get right

- **Drop the late targets.** By the time the policy answers, its first targets are in the past. Send the others,
  timed from now: playing the whole chunk from its start leaves the arm behind what the policy saw.
- **Ask the policy once before `servo_start()`.** A model's first answer is its slowest, and the cell ends a servo
  left 1 s without a batch. A first batch that holds the arm where it is (`cell.servo([2.0], [position])`) gives a
  slow start up to 3 s.
- **Move the gripper from another thread.** `gripper_move()` answers once the fingers have stopped, so in the loop it
  would hold up the batches. `Cell` is made for that: a call from one thread goes out while another waits.
- **Show the policy the same frames as in training.** See below.

## The same frames as your training data

`image()` gives the camera's own frame. On some cameras it is larger than the recorded ones (1024 × 768 for 640 × 480
recordings), and before the cell's first recording it is the full sensor. Cut it to your dataset's shape about its
centre, then shrink it, as the cell does when it records (`image_array()` and this need the images extra of
[step 2](get-started/install.md#install)):

```python
import cv2

def as_recorded(image, width=640, height=480):     # your episodes' size: episode.json's cameras
    h, w = image.shape[:2]
    if w * height > h * width:                     # wider than the dataset's frames: its sides cut
        keep = round(h * width / height)
        image = image[:, (w - keep) // 2 : (w - keep) // 2 + keep]
    else:                                          # taller, or the same shape: its top and bottom cut
        keep = round(w * height / width)
        image = image[(h - keep) // 2 : (h - keep) // 2 + keep]
    return cv2.resize(image, (width, height), interpolation=cv2.INTER_AREA)
```

## A complete program

[policy_loop.py](https://github.com/corentinplumet/cell-api/blob/main/examples/policy_loop.py) has all of this, with a
stand-in policy (one joint waving slowly) to replace with yours: GR00T's inference server, a LeRobot policy, your
own. Before anything moves it asks the policy once, shows how long it takes, and refuses a policy that can't keep up.

```bash
python policy_loop.py --host 10.0.0.20 --token ... --cameras cam1 cam2 --task "pick the red cube"
```

| Option | What | Default |
| --- | --- | --- |
| `--task` | what the policy should do, in words | none |
| `--cameras` | the cameras the policy sees | none |
| `--image-size WIDTH HEIGHT` | your dataset's image size (its episodes' `episode.json`) | 640 480 |
| `--seconds` | how long it runs | 20 |
| `--every-s` | how often the policy is asked (s) | 0.5 |
| `--max-delta-deg` | every joint stays within this of where the arm started: raise it once your policy behaves | 10 |
| `--gripper-force` | the grip's force (N) | 20 |

Ctrl-C ends the servo at once (the arm stops where it is); if the program dies, the cell ends the servo by itself 1 s
after the last batch ran out.
