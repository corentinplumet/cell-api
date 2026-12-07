# cell_api

A hackathon cell's robot, gripper and cameras from your laptop, in Python. Each cell runs a gateway on its own
computer; `cell_api` talks to it over the event's Wi-Fi, with your team's token. No ROS on your laptop, and the same
calls on every robot.

**Documentation: [cell-api.readthedocs.io](https://cell-api.readthedocs.io)**

## Install

Python 3.10 or newer:

```bash
pip install "cell-api @ https://github.com/corentinplumet/cell-api/archive/refs/tags/v0.2.0.zip"
# or, for images as arrays (+ numpy and opencv-python):
pip install "cell-api[images] @ https://github.com/corentinplumet/cell-api/archive/refs/tags/v0.2.0.zip"
```

This is the version the cells run (0.2.0). When the organisers announce a new one, run the same command with its
number: pip replaces the old one. No git needed.

## A first look

```python
from cell_api import Cell

cell = Cell("<the cell's address>", "<your team's token>")
print(cell.capabilities()["joint_names"])
print(cell.state()["position"])
```

Then `examples/first_steps.py`: it moves one joint 5° and back after you type `go`, opens and closes the gripper, and
saves an image. It isn't installed by pip: download it
([first_steps.py](https://raw.githubusercontent.com/corentinplumet/cell-api/v0.2.0/examples/first_steps.py)) or clone
the repository. Someone at the cell's emergency stop, the first time and every time your program moves the arm in a
new way.

```bash
python examples/first_steps.py --host <the cell's address> --token <your team's token>
```

## Tests

```bash
uv run --group dev pytest
```

## Releasing

1. `version` in `pyproject.toml` raised, and the install links (`README.md`, `docs/`: `v<version>.zip`, the
   example's link) moved to it: pip only replaces an installed client whose version changed.
2. The tests, and the docs as readthedocs.io builds them:
   `uv run --isolated --python 3.12 --with-requirements docs/requirements.txt --with . mkdocs build --strict`
   (readthedocs.io's Python: an older one resolves docs packages that don't fit together).
3. Commit, push, then a **new** tag `v<version>` (never a moved one), pushed: `git tag v0.1.2 && git push origin v0.1.2`.
