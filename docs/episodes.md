# Getting your episodes

Each episode you [record](recording.md) and keep is uploaded to your cell's folder in the organisers' cloud storage
(Google Cloud), within minutes. Your team downloads its episodes with its own key, then reads them in Python, without
ROS.

## 1. Your team's key

The organisers give your team one file, `team_key.json`. It reads your cell's episodes and nothing else, and can't
change them.

!!! warning "Keep the key private"
    Keep it out of any repository and any shared channel, and readable by you only.

    - macOS / Linux: `chmod 600 ~/team_key.json`
    - Windows: keep it in your user folder; only your account and the machine's administrators can read it there.

## 2. Find where your episodes are

The cell tells you:

```python
uploads = cell.record_status()["uploads"]
storage = uploads["store"].split()[-1]             # gs://<the storage>
for episode in uploads["uploaded"]:                # the last ones uploaded
    print(f"{storage}/{episode['path']}")          # gs://<the storage>/<your cell>/<the episode>
```

## 3. Download them

With Google's `gcloud` command ([how to install it](https://cloud.google.com/sdk/docs/install)). The first line keeps
these settings apart from your own Google login.

=== "Windows"

    ```powershell
    $env:CLOUDSDK_CONFIG = "$HOME\.cell-gcloud"
    gcloud auth activate-service-account --key-file "$HOME\team_key.json"
    gcloud storage ls gs://<the storage>/<your cell>/                      # every episode of your cell
    gcloud storage cp -r gs://<the storage>/<your cell>/<the episode> .    # one of them, into this folder
    ```

=== "macOS"

    ```bash
    export CLOUDSDK_CONFIG=~/.cell-gcloud
    gcloud auth activate-service-account --key-file ~/team_key.json
    gcloud storage ls gs://<the storage>/<your cell>/                      # every episode of your cell
    gcloud storage cp -r gs://<the storage>/<your cell>/<the episode> .    # one of them, into this folder
    ```

=== "Linux"

    ```bash
    export CLOUDSDK_CONFIG=~/.cell-gcloud
    gcloud auth activate-service-account --key-file ~/team_key.json
    gcloud storage ls gs://<the storage>/<your cell>/                      # every episode of your cell
    gcloud storage cp -r gs://<the storage>/<your cell>/<the episode> .    # one of them, into this folder
    ```

Replace the `<...>` parts with what step 2 printed. Listing shows the other cells' folder names too; reading their
files is refused.

## 4. What an episode holds

An episode is a folder with two things:

- **`episode.json`**: the task, the robot and its joint names, each camera's size and rate, the gripper's open and
  closed widths, when it started and ended, its outcome and score.
- **`bag/bag_0.mcap`**: the recording itself, in ROS 2's bag format (MCAP): every message with its time.

| In the recording | What |
| --- | --- |
| `/robot/state` | the arm: its joints (`position`, rad, in the episode's `joint_names` order) and its tool pose, at the robot's own rate; its `mode` as a number (0 unknown, 1 disabled, 2 ready, 3 freedrive, 4 paused, 5 protective stop, 6 emergency stop, 7 error) |
| `/robot/servo_applied` | each joint target the servo gave the arm while it ran: what the arm was told |
| `/gripper/state`, `/gripper/command` | the gripper's width, and what it was told (open, close, grip with its width and force) |
| `/cameras/<name>/image` | each camera's frames, as JPEGs at the dataset's size and rate |
| `/cameras/<name>/camera_info`, `/tf_static`, `/robot_description`, `/robot/capabilities` | the cameras' calibration (zeros until a camera is calibrated), the robot's model, what the robot can do |

## 5. Read it in Python

No ROS needed: `pip install mcap mcap-ros2-support`.

```python
from mcap.reader import make_reader
from mcap_ros2.decoder import DecoderFactory

def taken(msg) -> float:                           # when it was measured or taken (s, the cell's clock)
    return msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9

with open("<the episode>/bag/bag_0.mcap", "rb") as f:
    reader = make_reader(f, decoder_factories=[DecoderFactory()])
    summary = reader.get_summary()                 # what it holds: each topic and its number of messages
    for channel in summary.channels.values():
        print(channel.topic, summary.statistics.channel_message_counts.get(channel.id, 0))

    for _, _, _, msg in reader.iter_decoded_messages(topics=["/robot/state"]):
        print(taken(msg), list(msg.position))      # the joints

    for _, _, _, msg in reader.iter_decoded_messages(topics=["/cameras/cam1/image"]):
        jpeg = bytes(msg.data)                     # one frame: cv2.imdecode(), as for image()
```

A complete program: [read_episode.py](https://github.com/corentinplumet/cell-api/blob/main/examples/read_episode.py)
turns one episode into arrays, one step per camera frame: the joints, the tool's pose and the gripper at that instant,
each camera's frame, and as the action where the arm and the gripper were a step later.

```bash
python read_episode.py <the episode>                  # prints what it found
python read_episode.py <the episode> --save steps     # steps/steps.npz, steps/<camera>/000000.jpg ...
```

## When you build a dataset on it

- **Match by each message's own time** (`header.stamp`, above), not by when it was recorded: a camera frame is
  recorded several hundredths of a second after it was taken, the robot's state at once.
- **Skip the start**: the recording takes its topics one by one, so its first second or two can lack a camera or the
  robot. Begin where everything you use has started.
- **Size**: about 2 MB per second with two cameras, so 100 MB or more for a minute of demonstrations.

A dataset for training is built from these: for each camera frame, the robot's and the gripper's state at that time,
and as the action what the arm and the gripper were told next (`/robot/servo_applied`, `/gripper/command`) or, for a
demonstration by hand, where they were next.

Next, once your policy is trained: [Running a policy](policy.md).
