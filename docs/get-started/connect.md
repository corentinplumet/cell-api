# 1. Connect your laptop

Your laptop must be on the same network as the cell's computer. The organisers tell you which of the two ways your
cell uses:

- **[Option A: the event's Wi-Fi](#option-a-the-events-wi-fi)**: nothing to set up beyond joining the network.
- **[Option B: a cable](#option-b-a-cable-into-the-cells-switch)** into the cell's network switch: you give your
  laptop a fixed address, once.

Then, whichever option you used, [check that you reach the cell](#check-that-you-reach-the-cell).

## Option A: the event's Wi-Fi

1. Join the Wi-Fi network the organisers name.
2. Note **the cell's Wi-Fi address**, from the organisers.

That's all: go to [Check that you reach the cell](#check-that-you-reach-the-cell).

## Option B: a cable into the cell's switch

### Plug in

Plug the Ethernet cable into your laptop (through the USB-to-Ethernet adapter if your laptop has no Ethernet port) and
into the cell's network switch.

### Give your laptop its address

The cell's network doesn't hand out addresses automatically, so you type one in, once. You need:

- **your laptop's address**: one per laptop, from the organisers. Never use an address someone else has: two
  devices with the same address both stop working.
- **the network mask**: from the organisers, usually `255.255.255.0`.
- **router (gateway) and DNS: leave them empty.** The cable is only for the cell; your Wi-Fi can stay on for the
  internet.

In the steps below, replace the example address `10.0.0.201` with yours.

=== "Windows"

    1. Open PowerShell **as administrator**: Start menu, type `PowerShell`, right-click it, **Run as administrator**.
    2. Find your adapter's name:

        ```powershell
        Get-NetAdapter
        ```

        Look in the `Name` column for the adapter the cable is in, for example `Ethernet 2` (its `Status` is `Up` once
        the cable is plugged in).

    3. Give it your address (here the adapter `Ethernet 2` and the address `10.0.0.201`: change both to yours):

        ```powershell
        Set-NetIPInterface -InterfaceAlias "Ethernet 2" -Dhcp Disabled
        New-NetIPAddress -InterfaceAlias "Ethernet 2" -IPAddress 10.0.0.201 -PrefixLength 24
        ```

        `-PrefixLength 24` is the mask `255.255.255.0`; if the organisers gave you another mask, ask them for its
        prefix length.

    **After the event**, give the adapter back its automatic address:

    ```powershell
    Remove-NetIPAddress -InterfaceAlias "Ethernet 2" -IPAddress 10.0.0.201 -Confirm:$false
    Set-NetIPInterface -InterfaceAlias "Ethernet 2" -Dhcp Enabled
    ```

=== "macOS"

    1. **System Settings** → **Network** → your USB LAN adapter → **Details…** → **TCP/IP**.
    2. **Configure IPv4**: **Manually**.
    3. **IP Address**: yours. **Subnet Mask**: `255.255.255.0`. **Router**: leave it empty.
    4. **OK**.

    **After the event**: Configure IPv4 back to **Using DHCP**.

=== "Linux"

    1. **Settings** → **Network** → **Wired** → the gear icon → **IPv4**.
    2. **IPv4 Method**: **Manual**.
    3. **Address**: yours. **Netmask**: `255.255.255.0`. **Gateway**: leave it empty. DNS: leave it empty.
    4. **Apply**, then turn the wired connection off and on again.

    **After the event**: IPv4 Method back to **Automatic (DHCP)**.

## Check that you reach the cell

Ask your laptop to open a connection to the gateway's port, 5560. Replace `10.0.0.20` with the cell's address.

=== "Windows"

    In a normal PowerShell (no administrator needed):

    ```powershell
    Test-NetConnection 10.0.0.20 -Port 5560
    ```

    **It worked** if the last line says `TcpTestSucceeded : True`.

=== "macOS"

    ```bash
    nc -zv 10.0.0.20 5560
    ```

    **It worked** if it says `succeeded` (or `open`).

=== "Linux"

    ```bash
    nc -zv 10.0.0.20 5560
    ```

    **It worked** if it says `succeeded` (or `open`).

## If the check fails

| What you see | What it means | What to do |
| --- | --- | --- |
| Windows: `InterfaceAlias : Wi-Fi` while you use a cable | your laptop has no address on the cable | [give your laptop its address](#give-your-laptop-its-address) again, on the adapter the cable is in |
| your adapter has an address starting with `169.254.` | your laptop has no address on the cable | the same: [give your laptop its address](#give-your-laptop-its-address) |
| Windows: `PingSucceeded : True` but `TcpTestSucceeded : False` | the network works, but the cell's gateway isn't running | ask the organisers |
| it worked, then stopped after you joined another Wi-Fi | that Wi-Fi uses the same addresses as the cell's network | turn your Wi-Fi off while you work on the cell |
| nothing works | | check the cable or the Wi-Fi network, then ask the organisers |

## Next

Your laptop reaches the cell. Next: [2. Install cell_api](install.md).
