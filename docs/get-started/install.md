# 2. Install cell_api

## Check your Python

You need Python **3.10 or newer**.

=== "Windows"

    ```powershell
    python --version
    ```

    No Python, or an older one? Install it from [python.org](https://www.python.org/downloads/) and tick
    **Add python.exe to PATH** in the installer, then open a new PowerShell.

=== "macOS"

    ```bash
    python3 --version
    ```

    No Python, or an older one? Install it from [python.org](https://www.python.org/downloads/).

=== "Linux"

    ```bash
    python3 --version
    ```

    No Python, or an older one? Install it with your distribution's package manager.

## Make a project folder with its own environment (recommended)

A virtual environment is a folder that holds your project's Python packages, apart from the rest of your laptop: what
you install for the hackathon can't break anything else.

=== "Windows"

    ```powershell
    mkdir my-cell-project
    cd my-cell-project
    python -m venv .venv
    .venv\Scripts\Activate.ps1
    ```

    If PowerShell says *running scripts is disabled on this system*, run this once, then the last line again:

    ```powershell
    Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
    ```

=== "macOS"

    ```bash
    mkdir my-cell-project && cd my-cell-project
    python3 -m venv .venv
    source .venv/bin/activate
    ```

=== "Linux"

    ```bash
    mkdir my-cell-project && cd my-cell-project
    python3 -m venv .venv
    source .venv/bin/activate
    ```

Your prompt now starts with `(.venv)`. In every new terminal, go to the folder and run the last line again. From
here on, `python` means the environment's Python, on every system.

## Install

```bash
pip install "cell-api[images] @ https://github.com/corentinplumet/cell-api/archive/refs/tags/v0.4.0.zip"
```

This installs `cell_api` **0.4.0**, the version the cells run, together with NumPy and OpenCV for camera images as
arrays. No git needed.

??? note "A smaller install, without NumPy and OpenCV"
    ```bash
    pip install "cell-api @ https://github.com/corentinplumet/cell-api/archive/refs/tags/v0.4.0.zip"
    ```

    Everything works except [`image_array()`](../cameras.md) (images as arrays) and the camera's view in the
    [calibration window](../calibration.md). You can add them later by running the full command above.

**When the organisers announce a new version**, run the same command with its number in place of `0.4.0`: pip
replaces the old version.

## Check the install

```bash
python -c "import importlib.metadata as m; print(m.version('cell-api'))"
```

**It worked** if it prints `0.4.0`.

## Get the example programs

The examples aren't installed by pip. Download the first two into your project folder (you run them in steps 3
and 4):

=== "Windows"

    ```powershell
    curl.exe -O https://raw.githubusercontent.com/corentinplumet/cell-api/main/examples/check_cell.py
    curl.exe -O https://raw.githubusercontent.com/corentinplumet/cell-api/main/examples/first_steps.py
    ```

=== "macOS"

    ```bash
    curl -O https://raw.githubusercontent.com/corentinplumet/cell-api/main/examples/check_cell.py
    curl -O https://raw.githubusercontent.com/corentinplumet/cell-api/main/examples/first_steps.py
    ```

=== "Linux"

    ```bash
    curl -O https://raw.githubusercontent.com/corentinplumet/cell-api/main/examples/check_cell.py
    curl -O https://raw.githubusercontent.com/corentinplumet/cell-api/main/examples/first_steps.py
    ```

The others, for later, the same way (or [clone the repository](https://github.com/corentinplumet/cell-api)):

| Example | What it does | Guide |
| --- | --- | --- |
| [check_cell.py](https://raw.githubusercontent.com/corentinplumet/cell-api/main/examples/check_cell.py) | checks every part of your cell and says what to do about what isn't ready; moves nothing | [3. Talk to the cell](talk-to-the-cell.md#check-every-part-of-your-cell) |
| [first_steps.py](https://raw.githubusercontent.com/corentinplumet/cell-api/main/examples/first_steps.py) | prints the robot's state, moves the wrist 5° and back, uses the gripper, saves an image | [4. Move the arm](first-move.md) |
| [record_freedrive.py](https://raw.githubusercontent.com/corentinplumet/cell-api/main/examples/record_freedrive.py) | records a demonstration while you guide the arm by hand | [Recording demonstrations](../recording.md) |
| [read_episode.py](https://raw.githubusercontent.com/corentinplumet/cell-api/main/examples/read_episode.py) | turns one downloaded episode into arrays, where your training dataset starts | [Getting your episodes](../episodes.md) |
| [policy_loop.py](https://raw.githubusercontent.com/corentinplumet/cell-api/main/examples/policy_loop.py) | your trained policy driving the arm: observations in, targets out | [Running a policy](../policy.md) |
| [servo_wave.py](https://raw.githubusercontent.com/corentinplumet/cell-api/main/examples/servo_wave.py) | the servo by itself, the piece `policy_loop.py` is built on | [Streaming motion](../servo.md) |

## Next

`cell_api` is installed. Next: [3. Talk to the cell](talk-to-the-cell.md).
