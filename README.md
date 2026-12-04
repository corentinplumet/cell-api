# cell_api

A hackathon cell's robot, gripper and cameras from your laptop, in Python. Each cell runs a gateway on its own
computer; `cell_api` talks to it over the event's Wi-Fi, with your team's token. No ROS on your laptop, and the same
calls on every robot.

**Documentation: [cell-api.readthedocs.io](https://cell-api.readthedocs.io)**

## Install

Python 3.10 or newer:

```bash
pip install "cell-api @ git+https://github.com/corentinplumet/cell-api"            # or, for images as arrays:
pip install "cell-api[images] @ git+https://github.com/corentinplumet/cell-api"    # + numpy and opencv-python
```

## A first look

```python
from cell_api import Cell

cell = Cell("<the cell's address>", "<your team's token>")
print(cell.capabilities()["joint_names"])
print(cell.state()["position"])
```

Then `examples/first_steps.py`: it moves one joint 5° and back after you type `go`, opens and closes the gripper, and
saves an image. Someone at the cell's emergency stop, the first time and every time your program moves the arm in a
new way.

```bash
python examples/first_steps.py --host <the cell's address> --token <your team's token>
```

## Tests

```bash
uv run --group dev pytest
```
