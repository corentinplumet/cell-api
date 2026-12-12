# Get started

This path takes you from a fresh laptop to moving the arm, in four steps of a few minutes each. Do them in order:
each step ends with a check that tells you it worked.

1. [Connect your laptop](connect.md): put your laptop on the cell's network and check that you can reach the cell.
2. [Install cell_api](install.md): one `pip` command.
3. [Talk to the cell](talk-to-the-cell.md): your first program asks the robot what it is and where it is, then
   `check_cell.py` checks every part of the cell. Nothing moves.
4. [Move the arm](first-move.md): move the wrist 5° and back, open and close the gripper, save a camera image.

## How it fits together

```mermaid
flowchart LR
    laptop["Your laptop<br/>your Python program + cell_api"]
    gateway["The cell's computer<br/>the gateway, port 5560"]
    laptop -- "Wi-Fi or cable<br/>+ your team's token" --> gateway
    gateway --> robot["Robot arm"]
    gateway --> gripper["Gripper"]
    gateway --> cameras["Cameras"]
```

Your program never talks to the robot directly. Each call (`cell.state()`, `cell.move_j(...)`, ...) is one request
to the cell's **gateway** and one answer back. The gateway checks the request (your token, the speed, the joint
limits, the workspace) before anything moves, and answers either with a result or with the reason it refused.

## What you need

- [ ] A laptop with **Python 3.10 or newer** (Windows, macOS or Linux)
- [ ] From the organisers, for your cell:
    - **how your laptop reaches the cell**: the event's Wi-Fi, or a cable into the cell's network switch
    - **the cell's address**, for example `10.0.0.20`
    - **your team's token**, a long string of letters and digits
    - **its cameras' names** (`cam1`, `cam2`, ...): the cell doesn't list them
    - with a cable only: **an address for your laptop** and the network mask
- [ ] With a cable only: an **Ethernet cable**, and a **USB-to-Ethernet adapter** if your laptop has no Ethernet port
- [ ] **Someone at the robot's emergency stop** for step 4

!!! info "The addresses on these pages are examples"
    `10.0.0.20` stands for the cell's address and `10.0.0.201` for your laptop's. Use the ones the organisers give
    you. The gateway listens on port **5560**; the organisers tell you if your cell uses another.

Stuck at any step? [Troubleshooting](../troubleshooting.md) lists every error message and what to do about it.
