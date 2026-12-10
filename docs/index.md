# cell_api

A hackathon cell's robot, gripper and cameras from your laptop, in Python. Each cell runs a gateway on its own
computer; `cell_api` talks to it over the event's Wi-Fi, with your team's token. No ROS on your laptop, and the same
calls on every robot.

```bash
pip install "cell-api @ https://github.com/corentinplumet/cell-api/archive/refs/tags/v0.4.0.zip"
```

```python
from cell_api import Cell

cell = Cell("<the cell's address>", "<your team's token>")
print(cell.capabilities()["joint_names"])
print(cell.state()["position"])   # rad, in joint_names' order
```

- [Guide](guide.md): install, connect, the conventions, every call, what to do when something goes wrong.
- [Jogging](jogging.md): driving the arm by hand with a gamepad or SpaceMouse on the cell, and labelling demonstrations.
- [Reference](reference.md): every class and method, from the code.

Someone at the cell's emergency stop, the first time and every time your program moves the arm in a new way.
