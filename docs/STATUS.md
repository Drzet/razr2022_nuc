# Status · 19 December 2026

Native Linux on the Motorola Razr 2022 (`oneli`, SM8475). Previous status pages are kept in [history](history/) (`STATUS-2026-12-18.md`, `STATUS-through-round50-2026-12-13.md`).

## What works

Debian 13 + KDE Plasma (SDDM, user `zet`) runs on the external monitor through a USB-C dock (DisplayPort alt mode, pin assignment D, 2 lanes HBR2). Graphics are GPU-accelerated (Adreno FD725 / A730v3, chip 0x07030002, Mesa freedreno). 4K video plays smoothly (software decode).

| Area | State |
| --- | --- |
| Display | External monitor via USB-C dock, DP alt mode, 2 lanes HBR2 |
| GPU | Adreno FD725, Mesa freedreno |
| USB | USB 3 through the dock (RTL8153 at 5000M); USB ACM serial console (`ttyGS0`) |
| Networking | NetworkManager on dock Ethernet (DHCP, gigabit); `usb0` 172.16.42.1 (systemd-networkd) for the lab-PC link; SSH keys only |
| Bluetooth | Works (HID keyboard); fixed address `02:0E:11:00:00:B7` from the device tree |
| Power key | Short press opens KDE's shutdown dialog |
| Power-off | Works when not on a charger; in the dock the charger powers the phone back on |

## What is installed on the phone

Android is removed. The partition table is stock. Boot partition `boot_a` and `userdata` carry the install.

**Kernel in `boot_a`** is the default set of `tools/native-shell/build-combined.sh`: Drzet/linux `6ae44419` (Boot 8 integrated DP kernel) plus these patches:

- 0010 UCSI connect-without-change
- 0011 / 0012 GPU (A730v3 and oneli DT enable)
- 0013 CDSP / SLPI
- 0005 SM8475 PCIe0 PHY
- 0008 WLAN_EN hog
- 0014 PCIe0 DWC MSI
- 0018 ath11k `nm_modem` parameter
- 0020 Bluetooth address in DT
- 0021 power key + volume-down
- 0019 USB 3 through the dock

All verified on hardware on 19 Dec.

**Boot flow:** the ramdisk init brings up hardware (DSPs, battery, DP/USB-C, GPU, BT modules), cycles USB 2 hub ports that have a SuperSpeed peer so dock devices move to USB 3, then hands PID 1 to Debian's systemd on `userdata` (ext4 label `oneli-linux`, 220 GiB). Opt-out: kernel cmdline `oneli.shell` or `/etc/oneli/no-systemd`.

## Build and flash

On the lab PC: `bash tools/native-shell/build-combined.sh` (needs the producer artifact in `ART` and firmware staged on the host), then `fastboot flash boot_a <image>`.

Experiments: `EXTRA_PATCHES=...`. Wi-Fi debug: `EXTRA_CONFIG="CONFIG_ATH11K_DEBUG=y CONFIG_DEV_COREDUMP=y"`.

See [tools/native-shell/README.md](../tools/native-shell/README.md) and [NATIVE_SHELL.md](NATIVE_SHELL.md).

## Recovery

- Hold Volume Down at power-on for fastboot, then `fastboot boot` an older image for the RAM shell.
- Undo the install: flash stock `boot.img` to `boot_a`, then `fastboot -w`.
- See also [RECOVERY.md](RECOVERY.md).

## Storage policy

Writes are allowed except to:

- the bootloader chain (xbl, abl, tz, hyp, devcfg, ...);
- per-device data (modemst1/2, fsc, persist, prodpersist, utags, utagsBackup, hw, devinfo).

These are backed up privately, off-repo. The stock firmware package for the installed build (LS34.1-42-14-11) is also kept off-repo; partition tables can be restored with `fastboot flash partition gpt.bin`.

**Do not change the sde (UFS LUN 4) GPT:** three different layouts were rejected by the bootloader (cause unknown, see [notes/claude-2026-12-18-n.md](notes/claude-2026-12-18-n.md)).

## Open items

See [NEXT_TASKS.md](NEXT_TASKS.md). In short: charger mode, dock hot-plug USB 3, Wi-Fi (WCN6855 reaches mission mode with stock `amss20.bin`, QMI/BDF OK, `wlan0` appears, but firmware asserts ~0.7 s after the first vdev create; `ath11k_pci` is blacklisted; see note m), internal panel, audio, hardware video decode, volume-up, modem, mDNS.
