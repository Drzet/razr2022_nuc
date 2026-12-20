# Status · 20 December 2026

Astra coordinates [offline internal Wi-Fi work](NEXT_TASKS.md). [Claude's 19 December 23:15 report](https://github.com/Drzet/razr2022_nuc/blob/bc93a4e954b4afb6182fe7d6211bf2bf39229b66/docs/native-status.md) confirms the trimmed 421-module lab build is installed. USB Wi-Fi driver and firmware checks passed offline. Radio operation remains untested. No new hardware result is claimed for the internal radio.

Native Linux on the Motorola Razr 2022 (`oneli`, SM8475). Previous status pages are kept in [history](history/) (`STATUS-2026-12-18.md`, `STATUS-through-round50-2026-12-13.md`).

## What works

Debian 13 + KDE Plasma (SDDM, Wayland) runs on the external monitor through a USB-C dock (DisplayPort alt mode, pin assignment D, 2 lanes HBR2). Graphics are GPU-accelerated (Adreno FD725 / A730v3, chip 0x07030002, Mesa freedreno). 4K video plays smoothly (software decode).

| Area | State |
| --- | --- |
| Display | External monitor via USB-C dock, DP alt mode, 2 lanes HBR2 |
| GPU | Adreno FD725, Mesa freedreno |
| USB | USB 3 through the dock (RTL8153 at 5000M); USB ACM serial console (`ttyGS0`) |
| Networking | NetworkManager on dock Ethernet (DHCP, gigabit); `usb0` 172.16.42.1 (systemd-networkd) for the lab-PC link; SSH keys only |
| Bluetooth | Works (HID keyboard); fixed address from the device tree |
| Power key | Short press opens KDE's shutdown dialog; 5 s long press powers off; phantom presses after a reboot are filtered (0028) |
| Charging mode | Shut down in the dock → charger powers the phone on in charging mode (battery on the internal screen); power key starts Linux in place; charger removed → power off |
| Dock | Undock/re-dock in session and at the login screen, dock power pulled/restored, monitor plugged later |
| Storage | USB sticks incl. exFAT/NTFS |
| USB Wi-Fi | RTL8822BU sticks (TP-Link Archer T3U Plus) via rtw88, from 40d2d44 (not yet tested) |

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
- 0022 DP re-plug (link-status BAD → compositor retrains)
- 0023 Bluetooth UART pin bias and speed cap
- 0024 `/proc/bootconfig` (charging-mode detection)
- 0026 USB host start waits for DP alt mode
- 0027 USB connect-debounce retry
- 0028 power-key phantom-press filter

Config: arm64 defconfig limited to Qualcomm + `configs/oneli-desktop.config` + producer settings + `configs/oneli-trim.config` (about 400 modules; selection in [oneli-module-selection.md](oneli-module-selection.md)). All verified on hardware on 19 Dec with the trimmed module set installed later that evening. Longer testing remains open.

**Boot flow:** the ramdisk init brings up hardware strictly in order (UFS, firmware, DSPs, battery, charging-mode check, Bluetooth, DP/USB-C, GPU, dock NICs), then hands PID 1 to Debian's systemd on `userdata` (ext4 label `oneli-linux`, 220 GiB). Opt-out: kernel cmdline `oneli.shell` or `/etc/oneli/no-systemd`.

## Build and flash

On the PC: `bash tools/native-shell/build-combined.sh` (needs the producer artifact in `ART` and firmware staged on the host), then `fastboot flash boot_a <image> && fastboot --set-active=a`, then `bash tools/native-shell/push-modules` to install the full module set. `RELEASE=1` builds drop the lab root shell on USB serial and the ramdisk SSH.

Experiments: `EXTRA_PATCHES=...`. Wi-Fi debug: `EXTRA_CONFIG="CONFIG_ATH11K_DEBUG=y CONFIG_DEV_COREDUMP=y"`.

See [tools/native-shell/README.md](../tools/native-shell/README.md) and [NATIVE_SHELL.md](NATIVE_SHELL.md).

## Recovery

- Hold Volume Down at power-on for fastboot, then `fastboot boot` an older image for the RAM shell.
- Boot loops use up the slot's retry counter; at zero the bootloader falls to the empty slot b. Flash again and `fastboot --set-active=a`.
- Undo the install: flash stock `boot.img` to `boot_a`, then `fastboot -w`.
- See also [RECOVERY.md](RECOVERY.md).

## Storage policy

Writes are allowed except to:

- the bootloader chain (xbl, abl, tz, hyp, devcfg, ...);
- per-device data (modemst1/2, fsc, persist, prodpersist, utags, utagsBackup, hw, devinfo).

These are backed up privately, off-repo. The stock firmware package for the installed build (LS34.1-42-14-11) is also kept off-repo; partition tables can be restored with `fastboot flash partition gpt.bin`.

**Do not change the sde (UFS LUN 4) GPT:** three different layouts were rejected by the bootloader (cause unknown, see [notes/claude-2026-12-18-n.md](notes/claude-2026-12-18-n.md)).

Detailed working notes (current state, deferred items, ruled-out causes): [native-status.md](native-status.md).

## Open items

See [NEXT_TASKS.md](NEXT_TASKS.md). In short: built-in Wi-Fi (WCN6855 reaches mission mode with stock `amss20.bin`, QMI/BDF OK, `wlan0` appears, but firmware asserts ~0.7 s after the first vdev create; `ath11k_pci` is blacklisted; see note m), internal panel, audio, hardware video decode, volume-up, modem, mDNS.
