"""examples/read_episode.py, an episode as arrays, on a small episode written here (no ROS, no cell)."""

import json
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("mcap")
writer = pytest.importorskip("mcap_ros2.writer")

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
import read_episode  # noqa: E402

SEPARATOR = "=" * 80
HEADER = f"""{SEPARATOR}
MSG: std_msgs/Header
builtin_interfaces/Time stamp
string frame_id
{SEPARATOR}
MSG: builtin_interfaces/Time
int32 sec
uint32 nanosec
"""
STATE = f"""std_msgs/Header header
float64[] position
geometry_msgs/Pose tcp_pose
uint8 mode
{HEADER}{SEPARATOR}
MSG: geometry_msgs/Pose
geometry_msgs/Point position
geometry_msgs/Quaternion orientation
{SEPARATOR}
MSG: geometry_msgs/Point
float64 x
float64 y
float64 z
{SEPARATOR}
MSG: geometry_msgs/Quaternion
float64 x
float64 y
float64 z
float64 w
"""
GRIPPER = f"std_msgs/Header header\nfloat64 width\n{HEADER}"
IMAGE = f"std_msgs/Header header\nstring format\nuint8[] data\n{HEADER}"
TARGETS = f"std_msgs/Header header\nfloat64[] position\n{HEADER}"
T0 = 1000  # the recording's first second, on the cell's clock


def header(t: float) -> dict:
    return {"stamp": {"sec": int(t), "nanosec": round((t - int(t)) * 1e9)}, "frame_id": ""}


def episode(tmp_path, gripper=True, widths=(0.1, 0.0), camera_from=0.5, servo=0) -> Path:
    """Two seconds of a robot whose first joint is the seconds since the start (so a step's joint says its time), the
    tool's x the same; a 10 fps camera starting later, each frame named by its number and recorded 70 ms after it
    was taken; a gripper closing from 0.1 m to 0 over the two seconds."""
    folder = tmp_path / "CELL-20261211-000000"
    (folder / "bag").mkdir(parents=True)
    info = {
        "episode": folder.name,
        "task": "a test",
        "robot": {"robot": "fake", "joint_names": ["j1", "j2"]},
        "cameras": [{"name": "cam1", "width": 8, "height": 6, "fps": 10.0}],
        "gripper": {"model": "fake", "open_width_m": widths[0], "closed_width_m": widths[1]} if gripper else None,
        "outcome": None,
    }
    (folder / "episode.json").write_text(json.dumps(info))
    with open(folder / "bag" / "bag_0.mcap", "wb") as f:
        w = writer.Writer(f)
        schemas = {
            "/robot/state": w.register_msgdef("robot_interfaces/msg/RobotState", STATE),
            "/gripper/state": w.register_msgdef("gripper_interfaces/msg/GripperState", GRIPPER),
            "/cameras/cam1/image": w.register_msgdef("sensor_msgs/msg/CompressedImage", IMAGE),
            "/robot/servo_applied": w.register_msgdef("sensor_msgs/msg/JointState", TARGETS),
        }

        def write(topic: str, t: float, message: dict, late: float = 0.0) -> None:
            at = int((T0 + t + late) * 1e9)
            w.write_message(topic=topic, schema=schemas[topic], message=message, log_time=at, publish_time=at)

        for k in range(201):  # the robot, 100 a second
            t = k / 100
            pose = {"position": {"x": t, "y": 0.0, "z": 0.2}, "orientation": {"x": 0.0, "y": 1.0, "z": 0.0, "w": 0.0}}
            mode = read_episode.FREEDRIVE if t < 1.0 else 2
            write("/robot/state", t, {"header": header(T0 + t), "position": [t, -1.0], "tcp_pose": pose, "mode": mode})
        for k in range(21 if gripper else 0):  # the gripper, 10 a second
            t = k / 10
            write("/gripper/state", t, {"header": header(T0 + t), "width": 0.1 - 0.05 * t})
        for k in range(int((2.0 - camera_from) * 10) + 1):  # the camera, 10 a second, from camera_from on
            t = camera_from + k / 10
            image = {"header": header(T0 + t), "format": "jpeg", "data": f"frame {k}".encode()}
            write("/cameras/cam1/image", t, image, late=0.07)
        for k in range(servo):
            write("/robot/servo_applied", k / 100, {"header": header(T0 + k / 100), "position": [0.0, 0.0]})
        w.finish()
    return folder


def test_the_steps_begin_when_everything_has_started_and_each_holds_that_instant(tmp_path):
    """The camera starts 0.5 s in: so do the steps, one per frame; each step's joints are the robot's at the frame's
    own time (not at the 70 ms later it was recorded), its action the next step's."""
    steps = read_episode.read(episode(tmp_path))
    assert steps["fps"] == 10.0 and steps["skipped"] == pytest.approx(0.5)
    count = len(steps["t"])
    assert count == 15  # frames at 0.5, 0.6 ... 2.0: 16, the last one only another's action
    assert steps["t"] == pytest.approx(np.arange(count) / 10)
    assert steps["joints"][:, 0] == pytest.approx(0.5 + np.arange(count) / 10)  # the joint says the time
    assert steps["joints"][:, 1] == pytest.approx(-1.0)
    assert steps["tcp_pose"][:, 0] == pytest.approx(0.5 + np.arange(count) / 10)
    assert steps["tcp_pose"][0, 3:] == pytest.approx([0.0, 1.0, 0.0, 0.0])
    assert steps["frames"]["cam1"] == [f"frame {k}".encode() for k in range(count)]
    assert steps["frame_off"]["cam1"] < 1e-6
    assert steps["action"][:, 0] == pytest.approx(steps["joints"][:, 0] + 0.1)  # where the arm was a step later


def test_the_gripper_goes_from_0_open_to_1_closed_and_is_the_actions_last_number(tmp_path):
    steps = read_episode.read(episode(tmp_path))
    count = len(steps["t"])
    assert steps["gripper_width"] == pytest.approx(0.1 - 0.05 * (0.5 + np.arange(count) / 10))
    assert steps["gripper"] == pytest.approx(0.5 * (0.5 + np.arange(count) / 10))  # half closed after a second
    assert steps["action"].shape == (count, 3)
    assert steps["action"][:, 2] == pytest.approx(steps["gripper"] + 0.05)


def test_an_episode_without_a_gripper_or_without_its_widths(tmp_path):
    none = read_episode.read(episode(tmp_path / "a", gripper=False))
    assert none["gripper"] is None and none["gripper_width"] is None and none["action"].shape[1] == 2
    unknown = read_episode.read(episode(tmp_path / "b", widths=(None, None)))
    assert unknown["gripper"] is None and unknown["gripper_width"] is not None and unknown["action"].shape[1] == 2


def test_what_moved_the_arm_is_told(tmp_path):
    steps = read_episode.read(episode(tmp_path, camera_from=0.0, servo=7))
    assert steps["freedrive"] == pytest.approx(0.5)  # by hand for the first of its two seconds
    assert steps["servo_targets"] == 7 and steps["jog_targets"] == 0


def test_another_rate_can_be_asked(tmp_path):
    steps = read_episode.read(episode(tmp_path), fps=5)
    assert steps["t"] == pytest.approx(np.arange(len(steps["t"])) / 5)
    assert steps["frames"]["cam1"][:3] == [b"frame 0", b"frame 2", b"frame 4"]


def test_the_program_says_what_it_found_and_saves_it(tmp_path, capsys):
    folder = episode(tmp_path)
    assert read_episode.main([str(folder), "--save", str(tmp_path / "out")]) == 0
    out = capsys.readouterr().out
    for line in (
        'CELL-20261211-000000: "a test" (fake, fake), outcome: none given',
        "15 steps at 10 a second (1.5 s), after 0.5 s of the recording without a camera or the robot",
        "joints    (15, 2)  rad: j1, j2",
        "action    (15, 3)  the next step's joints and gripper",
        "cam1      15 JPEGs",
    ):
        assert line in out
    saved = np.load(tmp_path / "out" / "steps.npz")
    assert set(saved.files) == {"t", "joints", "tcp_pose", "gripper_width", "gripper", "action"}
    assert saved["action"].shape == (15, 3)
    assert (tmp_path / "out" / "cam1" / "000014.jpg").read_bytes() == b"frame 14"


def test_a_folder_that_isnt_an_episode_says_so(tmp_path, capsys):
    assert read_episode.main([str(tmp_path)]) == 1
    assert "not read:" in capsys.readouterr().out
