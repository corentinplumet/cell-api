# cell_api

A hackathon cell's robot, gripper and cameras from your laptop, in Python. Each cell runs a gateway on its own
computer; `cell_api` talks to it over the event's Wi-Fi, with your team's token. No ROS on your laptop, and the same
calls on every robot.

**Documentation: [cell-api.readthedocs.io](https://cell-api.readthedocs.io)**

## Install

Python 3.10 or newer:

```bash
pip install "cell-api @ https://github.com/corentinplumet/cell-api/archive/refs/tags/v0.4.0.zip"
# or, for images as arrays (+ numpy and opencv-python):
pip install "cell-api[images] @ https://github.com/corentinplumet/cell-api/archive/refs/tags/v0.4.0.zip"
```

This is the version the cells run (0.4.0). When the organisers announce a new one, run the same command with its
number: pip replaces the old one. No git needed.

## A first look

```python
from cell_api import Cell

cell = Cell("<the cell's address>", "<your team's token>")
print(cell.capabilities()["joint_names"])
print(cell.state()["position"])
```

New to the cells? Follow **[Get started](https://cell-api.readthedocs.io/en/latest/get-started/)**: connect your
laptop, install, talk to the cell and check it with `examples/check_cell.py`, then move the arm with
`examples/first_steps.py` (someone at the cell's emergency stop, the first time and every time your program moves the
arm in a new way).

## From your first call to a policy

The examples, in the order a team meets them. They aren't installed by pip: clone the repository to have them all.

| | Example | What it is for |
| --- | --- | --- |
| 1 | `check_cell.py` | is your cell ready? What it has and whether each part answers. It moves nothing: run it first, and again when something stops answering |
| 2 | `first_steps.py` | your first motion: the wrist's last joint 5° and back, then the gripper, each after its own `go`; an image |
| 3 | `record_freedrive.py` | a demonstration by hand, recorded on the cell and uploaded ([with a gamepad](https://cell-api.readthedocs.io/en/latest/jogging/)) |
| 4 | `read_episode.py` | one downloaded episode as arrays, where your training dataset starts ([getting your episodes](https://cell-api.readthedocs.io/en/latest/episodes/)) |
| 5 | `policy_loop.py` | your trained policy driving the arm: observations in, targets out ([running a policy](https://cell-api.readthedocs.io/en/latest/policy/)) |

`servo_wave.py` is the servo by itself, the piece `policy_loop.py` is built on.

## The documentation's sources

`docs/` (built by `mkdocs.yml`, on readthedocs.io): `get-started/` is the step-by-step path for a new team, one page
per topic next to it (moving, gripper, cameras, servo, recording, jogging, episodes, policy, calibration, troubleshooting), and
`reference.md` (the calls at a glance, then the API from the docstrings). `guide.md` is the old single-page guide's
headings, out of the menu, so links into it still land.

## Tests

```bash
uv run --group dev pytest
```

## Releasing

1. `version` in `pyproject.toml` raised, and the install links (`README.md`, `docs/`, the examples' `INSTALL`:
   `v<version>.zip`) moved to it: pip only replaces an installed client whose version changed. The docs' links to the
   examples point at `main`.
2. The tests, and the docs as readthedocs.io builds them:
   `uv run --isolated --python 3.12 --with-requirements docs/requirements.txt --with . mkdocs build --strict`
   (readthedocs.io's Python: an older one resolves docs packages that don't fit together).
3. Commit, push, then a **new** tag `v<version>` (never a moved one), pushed: `git tag v0.1.2 && git push origin v0.1.2`.
