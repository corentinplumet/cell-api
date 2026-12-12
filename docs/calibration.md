# Calibrating a camera

!!! info "Needs cell_api 0.5.0 or newer"
    `calibrate()` and the `calibration_*` calls come with version 0.5.0. The organisers tell you when the cells run
    it; then install it as in [step 2](get-started/install.md#install), with `0.5.0` in place of `0.4.0`.

A camera's calibration tells where the camera is (fixed in the cell, or on the gripper) and the parameters of its
lens. The robot moves a ChArUco board in front of the camera (or the camera in front of the board), and the cell
computes the calibration from the images.

!!! warning "A saved calibration is everyone's"
    Saving replaces the camera's calibration **for everyone using the cell**, from the cell's next start (the
    organisers restart it). Save only a calibration that PASSED.

## Open the calibration window

```python
cell.calibrate("cam2")                  # a camera fixed in the cell: the gripper holds the board
cell.calibrate("cam1", mount="tool")    # a camera on the gripper: the board lies flat on the table
```

`calibrate()` opens a window with the steps' buttons, the camera's view with the board found on it, the step's state
and the calibration's log. It returns when you close the window.

`mount`: `"fixed"` for a camera fixed in the cell, `"tool"` for a camera on the gripper. Left out, it is where the
camera's last calibration says, or `"fixed"`.

## The steps

!!! danger "Safety"
    Plan and Collect move the arm: someone at the emergency stop. Live view ON lets the arm go slack: hold it.

1. **Place the board.** Click **Live view ON**: the arm goes slack (freedrive), and the view shows the board as the
   camera sees it and where to put it. Move the arm by hand until the view says the board is placed, then click
   **Live view OFF**: the arm holds again.
2. **Collect the images**, without touching the board in between:
    - **1. Plan main**: plans a few small moves along the camera's axes, then the poses, around where you left the arm;
    - **2. Collect main**: the robot visits them, one image each;
    - **3. Plan val** and **4. Collect val**: a smaller set, to check the result.
3. **Solve and save.** **5. Solve** shows each check OK or FAIL, then PASSED or FAILED. Click **6. Save** only after
   PASSED.

**STOP** stops the running step, and the arm.

**Greyed buttons** can't be used at the moment: during the live view, the steps that move the arm (hands may be on
it); during a step, all but STOP and Live view OFF.

**Closing the window** ends the live view, and stops a running step once you confirm.

## What the window needs

- **Python's tkinter**, which draws the window. The Python installers from python.org include it. On Linux, install
  it with your package manager if it's missing (`sudo apt install python3-tk` on Ubuntu).
- **For the camera's view**: NumPy and OpenCV, which the full install of [step 2](get-started/install.md#install) has.
  Without them, the buttons, the state and the log work all the same.

## Without the window

The same steps from your own code: `calibration_select(camera, mount)`, `calibration_live(camera, on)`,
`calibration_step(camera, step)`, `calibration_stop()`, `calibration_status()` and `calibration_image()`. The steps,
in order: `plan_main`, `collect_main`, `plan_val`, `collect_val`, `solve`, `save`. Details: the
[Reference](reference.md).
