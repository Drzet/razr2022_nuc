# oneli-linux-alpha1 (19 Dec 2026)

First usable build of mainline Linux with Debian 13 + KDE Plasma on the
Motorola Razr 2022 ("oneli", XT2251-1, Snapdragon 8+ Gen 1 / SM8475),
used through a USB-C dock with an external monitor.

Built from `razr2022_nuc` tag `oneli-linux-alpha1` with
`tools/native-shell/build-combined.sh` (kernel `Drzet/linux@6ae44419` + the
patch set listed in the script, config `BASE=union`).

## What works
- Boot from `boot_a` (Android boot image v4, ~46 MiB) into a small ramdisk that
  brings up storage, DSPs and display, then hands PID 1 to Debian's systemd on
  the `userdata` partition (ext4). Android is removed; the partition table is stock.
- KDE Plasma (Wayland) on an external monitor through the dock: DisplayPort
  alt mode, 2 lanes HBR2, up to 2560x1440@60; GPU acceleration (Adreno 730,
  freedreno FD725).
- Dock hot-plug: dock with the phone running, undock/re-dock, dock power
  removed or restored: the desktop comes back on its own (patch 0022).
- USB 3 (5 Gb/s) through the dock: Ethernet (RTL8153, DHCP via
  NetworkManager), USB storage incl. exFAT/NTFS, input devices.
- Bluetooth (WCN6855): keyboards/mice, autostart.
- Power key: KDE shutdown dialog; volume down key.
- Shutdown while docked → charging screen (off-mode charging); power key boots
  Linux; removing the charger powers off.
- A/B slot marked successful each boot (no "No bootable A/B slot" loops).
- SSH (keys only) over the dock's Ethernet or USB (172.16.42.1 when the phone
  is plugged into a PC).

## Known issues
- Occasional hard resets with no log: after flashing / cold boots (1-3 boot
  loops, then fine) and sometimes on plugging a bus-powered USB-C video
  adapter. Under investigation.
- Wi-Fi: not working (firmware crashes on interface start).
- Bus-powered USB-C → DP adapters: link trains, no picture (adapter drops
  off the link); 4-lane DisplayPort (needed for 1440p > 60 Hz) not supported yet.
- Through an HDMI dock the monitor decides the limit (often 1440p@60).
- Unplugging the dock's power resets every device behind the dock (hardware);
  unmount USB storage first.
- After a dock reset a USB device can come back on USB 2 (480M). The udev rule
  from `deb-usb3-hotplug` cycles such ports; if a device stays on USB 2,
  re-plug it. Root cause not yet understood.
- Suspend is disabled (the phone does not resume).
- Not yet: internal screen, audio, modem/calls, cameras, sensors.

## Install / update
1. Build on a Linux machine (WSL works): `RELEASE=1 bash tools/native-shell/build-combined.sh`
   (see `docs` for the one-time inputs). Without `RELEASE=1` you get the lab
   build: a root shell on the USB serial port and SSH without a password in the
   ramdisk (boot, charging mode), for bring-up and recovery only.
2. Phone in fastboot (Volume Down at power-on): `fastboot boot <img>` to test,
   then `fastboot flash boot_a <img>`.
3. After each new build: `tools/native-shell/push-modules` copies the full module
   set into Debian (the boot image carries only the boot drivers). The boot log
   says `oneli-up: modules: full set kept (N)` when it matches the flashed build.
4. Once per Debian install: run `deb-usb3-hotplug` on the phone (USB 3 for
   devices hot-plugged behind the dock).

## Recovery
- Volume Down at power-on → fastboot → flash a previous image.
- Stock Android: flash the stock `boot.img` to `boot_a` and `fastboot -w`;
  partition tables via `fastboot flash partition gpt.bin` from the stock package.
- Never write the bootloader chain or per-device partitions (modemst, fsc,
  persist, utags, …); keep your own backups of those.

## Firmware
The kernel, patches and device tree are GPL. Signed device firmware (modem,
ADSP/CDSP/SLPI) is never shipped: the ramdisk loads it from the phone's own
`modem_a` partition. GPU and Bluetooth firmware in the ramdisk must be the
linux-firmware versions (redistributable with their licence) before any image
is published; this is to be verified for alpha1.
