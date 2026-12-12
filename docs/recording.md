# Recording demonstrations

The cell records your demonstrations for your team's training. You move the arm however you like (by hand in
freedrive, with a [controller](jogging.md), with the [servo](servo.md), with moves), and the cell records the robot's
state, the gripper's and every camera. Each episode you keep is uploaded for your team within minutes.

## An example: a demonstration by hand

```python
cell.freedrive(True)                          # the arm goes slack: hold it and guide it
episode = cell.record_start("pick the red cube and put it in the box")
input("Enter when done: ")
print(cell.record_stop(outcome="success"))    # kept and uploaded; record_stop(keep=False) deletes it
cell.freedrive(False)                         # the arm holds its position again
print(cell.record_status())
```

A complete program: [record_freedrive.py](https://raw.githubusercontent.com/corentinplumet/cell-api/main/examples/record_freedrive.py).
It turns freedrive on, Enter starts the recording, Enter again stops and keeps it, `d` then Enter discards it.

!!! warning "Safety"
    Someone at the emergency stop. In freedrive the arm moves under your hand: hold it.

## Starting: `record_start(task)`

- `task`: what the demonstration does, in your words, at most 1000 characters. It becomes your dataset's task.
- It returns **once the recording runs**, with the episode's id. That takes a few seconds: the cameras switch to their
  dataset size and rate.
- It is refused, with the reason, when:
    - an episode is already recording;
    - the cell's disk is short of space;
    - the robot sends no state;
    - a camera can't switch to its dataset mode, or runs too slowly.

**Everything the arm does is recorded**, however it moves. Start when you're ready to move and stop when the task is
done: the frames before and after are in the episode too.

## Stopping: `record_stop(keep=True, outcome=None, score=None)`

| Argument | What |
| --- | --- |
| `keep` | `True` (the default): the episode is kept and uploaded. `False`: it is deleted |
| `outcome` | `"success"` or `"failure"`: how the demonstration went. Left out, the episode has no label (never taken as a success) |
| `score` | a number from 0 to 1: how well it went. Left out, no score |

It returns the episode's id, its length and where it goes.

!!! warning "An invalid outcome or score refuses the stop"
    Any outcome other than `"success"` or `"failure"`, or a score outside 0 to 1, raises `CellError`, and **the
    episode keeps recording**. Call `record_stop()` again with valid values.

**An episode stops by itself after 10 minutes**, and is kept.

## Following the recordings: `record_status()`

```python
status = cell.record_status()
status["recorder"]   # recording or not: the episode, its task, its seconds so far, how the last one ended, free disk
status["uploads"]    # the episodes waiting for upload, the one uploading, the last ones uploaded, the last error
```

## Recording with a controller

With [jogging](jogging.md), the person at the gamepad starts and ends each episode with its buttons, and labels it
a success or a failure. The gamepad reuses the last task given on this cell, so give it once from your laptop first,
with `record_start(task)`. That call records an episode like any other: end it with `record_stop()`
(`keep=False` to discard it). Details: [Jogging and recording](jogging.md#jogging-and-recording).

## The cameras after a recording

After an episode, the cameras stay in their dataset mode, so the next episode starts at once. `image()` then gives
the camera's frame in that mode, which isn't always the recorded size: the recording cuts each frame to the dataset's
shape (640 × 480 unless the organisers say otherwise) and shrinks it. A policy needs the same done to what it sees:
[the same frames as your training data](policy.md#the-same-frames-as-your-training-data).

## Your recorded data

Kept episodes are uploaded for your team within minutes of their end. Downloading and reading them:
[Getting your episodes](episodes.md).
