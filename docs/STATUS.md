# Oneli lab status · 25 December 2026

**26 December 2026, 17:27: `margay2` (`7.3.0-rc6-margay2`, image `3492aa87`) is installed on `boot_a`, way back margay1.** New against margay1: inner screen powered off once before its first start (picture at once in both RAM starts), core voltage for the storage, recovery of graphics and decoder, cameras also after a start out of charging mode, audio drivers at boot with microphone and DisplayPort output. Open: loudspeakers, thin lines through text on the inner screen, outer screen on with a monitor, KWin crashes, focus and colours of the cameras.

**26 December 2026, 07:27: `margay1` (`7.3.0-rc6-margay1`, image `37ce90a8`) is installed on `boot_a`, way back in3.** New against in3: graphics reset after a failed switch, CPU capacities, Wi-Fi link without L0s, both rear cameras turned upright (main camera seen upright), brightness report. Known: inner screen dark after 2 of 3 starts from RAM. Built-in loudspeakers and microphones shown to work in tests, not part of the installed system yet.

**Installed on A: in3, image `8ae30eaf`, since 25 December 19:35.** in2 plus the fix against lost graphics answers (g01, g02) and the preparation for sound over DisplayPort, no audio driver. Inner display and touch, both rear cameras, Iris decoding, battery monitoring, fingerprint for unlock, sudo and admin windows, automatic rotation with lock button, screens by the fold line. [in3](https://github.com/Drzet/razr2022_nuc/blob/c316aceb3b39041a367cbf9d15d82d682232aa7b/docs/handoffs/oneli-in3.md) · [queue](NEXT_TASKS.md). Rollback: in2 `b1cab736`. Not yet shown: the clock after a power-off. Next kernel: `margay1`.

## Record of 23 December

**Desktop on A at that time: Iris2 2ccb7fe8.** Hardware H.264 and 8-bit HEVC decode accepted. The next build must include flip monitoring before sustained load. [Integration record](INTEGRATION-2026-12-23.md) covers the pins, rollback and measurements.

The separate RAM diagnostic recorded 138 samples over 461 s. The flip pack started at 39.6 °C **after** docked decode and cooled to 36.6 °C. It read 0 mA with and without cat5 power. The charger enable line was asserted but its charge bit was off. No evidence yet of a 40 °C regulator from this run. The desktop percentage covers the main pack alone.

Debian 13 runs from userdata on slot A with an accelerated dock desktop. **The PID 1 guard passed six cold starts provisionally. The separate USB handover reset remains unresolved.** This is a development tree. No release or handset change is approved by this record.

| Evidence | What it establishes |
|---|---|
| 19–20 Dec · 40d2d44, oneli-shell-923cfdfe.img | Historical lab desktop and Profile B observations. Preserve the private image and matching modules. |
| 21 Dec · 053610c, image label 88e520c3 | Includes PR 21 and DWC3 patch 0030. Two clean subset starts have unknown cold/warm status. The larger module set looped. This comparison alone cannot identify a module. |
| 22 Dec 00:30 · 0031–0034 | Audio enabled, still looped. The missing timeout line cannot prove a reply. Optional 0036 was absent. |
| 22 Dec 00:52 image #3 · e929714, results at 01:20 | Internal audio and APR omitted. Five clean warm reboots, both cold starts looped before settling. FastRPC exclusion also saw a loop. ADSP battery services remain relevant. |
| 3c65e0f · offline tools | Includes an optional pre-handoff pause and corrected controls. No evidence that this ramdisk is installed. |

**Image #3 provenance.** Claude’s 22 December review reports a native cat5 GCC 14 build, 400 modules and GPU/BT inputs from linux-firmware main in place of Lynx staging (BT BTFW.HSP.2.1.0-00680). The earlier 397 and 421 counts describe other records. The upstream branch name is not a firmware pin. Confirm the actual boot image, module tar, dp-art2 input hashes and firmware revision against retained files. No full digests were supplied in the review.

[Native record](native-status.md) · [Timestamp correction and test order](notes/reset-loop-review-2026-12-22.md) · [Hardware register](HARDWARE_STATUS.md) · [Queue](NEXT_TASKS.md)

**22 December update.** [PID 1 evidence](notes/init-handoff-race-2026-12-22.md) records the verified original image 54bee73a and the init-only candidate 69a1eefa built at 4bf5ed7. All six power-key starts reached Debian without recorded retries or handler messages. The guard prevents an inherited reboot handler from restarting the phone in a child. It cannot establish the cause of every historical loss. The service that loads Wi-Fi starts later, and its state was unrecorded during the trials. Dock use and later Wi-Fi behaviour remain unqualified. No repeat campaign. Follow the [queue](NEXT_TASKS.md).

**Working desktop, 22 December 20:38.** Image `oneli-shell-2ccb7fe8.img`, release `7.3.0-rc6-dpdiag-iris2-g6ae444199945-dirty`, 400 modules, PID 1 guard included, accepted by Astra. Rollback `oneli-shell-afd7e99b.img`.

## Hardware video decoding · 22 December

H.264 and HEVC 8-bit play on the Iris decoder: bit exact over V4L2 and VA-API, with correct pictures in Firefox, Vivaldi and Moonlight. Kernel part and package are opt-in. [Results, limits and build](handoffs/oneli-iris.md) · [Firefox drops, Vivaldi colour, 10-bit](notes/iris-followups-2026-12-22.md). Streaming at 60 FPS and delay wait for a faster host.

## Graphics and video · 21 December, before Iris was installed

The owner reported renderD128 and Turnip Adreno 725, device 0x7030002, Mesa 26.1.6-1~bpo13+1, Vulkan device API 1.4.354, instance 1.4.309. llvmpipe was also enumerated. Verify an actual draw with the selected hardware device. Freedreno OpenGL rendering has separate evidence.

The installed Iris aliases lacked SM8450/8475, the live name search found only video-thermal and no video device was present. [Firmware files](../firmware/README.md) were listed. [Optional Iris](handoffs/oneli-iris.md) and [ARM64 playback tools](handoffs/oneli-video-userspace.md) are delivered offline. Test binding, direct H.264 frames and reopen before VA-API or browser claims. Keep normal video clocks for that trial.

## Historical installation record · 20 December

The following snapshot documents prior results and owner procedures. The 421-module count and patch list apply to that period. Do not use old flash or wipe instructions for routine recovery. The current trial uses the [owner run sheet](handoffs/oneli-cold-start-prep-2026-12-22.md#owner-run-sheet).

**20 December result.** The then-installed 421-module build now has working internal Wi-Fi. The main alpha1 blocker is a hard reset when docking after USB network activity. End USB network sessions before unplugging. [Test plan](NEXT_TASKS.md) · [20 December engineering notes](https://github.com/Drzet/razr2022_nuc/blob/8d6882976a8f5101d7744a95c1e2a2e6c944f98a/docs/native-status.md)

Native Linux on the Motorola Razr 2022 (`oneli`, SM8475). Previous status pages are kept in [history](history/) (`STATUS-2026-12-18.md`, `STATUS-through-round50-2026-12-13.md`).

## What works

Debian 13 + KDE Plasma (SDDM, Wayland) runs on the external monitor through a USB-C dock (DisplayPort alt mode, pin assignment D, 2 lanes HBR2). Graphics are GPU-accelerated (Adreno FD725 / A730v3, chip 0x07030002, Mesa freedreno). 4K video plays smoothly (software decode at that time; hardware decode since 22 December, see above).

| Area | State |
| --- | --- |
| Display | External monitor via USB-C dock, DP alt mode, 2 lanes HBR2 |
| GPU | Adreno FD725, Mesa freedreno |
| USB | USB 3 through the dock (RTL8153 at 5000M); USB ACM serial console (`ttyGS0`) |
| Internal Wi-Fi | WCN6855 hw2.1, `wlp1s0`, NFA765 04685 IOE with Motorola board and regulatory data. [5 GHz association without Ethernet](https://github.com/Drzet/razr2022_nuc/blob/b579466eda57f1ca40772feeb72598dabc44c149/docs/handoffs/oneli-wifi-docked-2026-12-20.md). Throughput and long-term reliability remain open. |
| Networking | NetworkManager on dock Ethernet (DHCP, gigabit); `usb0` 172.16.42.1 (systemd-networkd) for the lab-PC link; SSH keys only |
| Bluetooth | Keyboard worked alongside Wi-Fi and Ethernet on the final docked boot. One intermediate failure remains unexplained. |
| Power key | Short press opens KDE's shutdown dialog; 5 s long press powers off; phantom presses after a reboot are filtered (0028) |
| Charging mode | Shut down in the dock → charger powers the phone on in charging mode (battery on the internal screen); power key starts Linux in place; charger removed → power off |
| Dock | Desktop and greeter reconnect demonstrated. Intermittent partial enumeration and the PC-to-dock reset remain open. |
| Storage | USB sticks incl. exFAT/NTFS |
| USB Wi-Fi | RTL8822BU sticks (TP-Link Archer T3U Plus) via rtw88, from 40d2d44 (not yet tested) |

## Evidence and release limits

- [Desktop installation](notes/claude-2026-12-18-n.md), [1440p output](notes/claude-2026-12-18-j.md) and [Freedreno rendering](notes/claude-2026-12-18-l.md) were demonstrated on the development handset. Release packaging, recovery and sustained operation still need qualification. USB 5000M describes bus speed.
- [Corrected CPU display components](https://github.com/Drzet/razr2022_nuc/commit/28b7df35e327068a7943ad0c39ed3afbb25e56cc) and [GPU variant](https://github.com/Drzet/razr2022_nuc/commit/cb2282669fbba2b502309065d95e6d6937fa9581) are separate build evidence. The installed image uses the combined patch series below.
- [Profile B](WIFI_REVIEW_2026-12-20.md) is a local Debian setup. The service loads the blacklisted driver explicitly after firmware selection. The [installer candidate](https://github.com/Drzet/razr2022_nuc/blob/8d6882976a8f5101d7744a95c1e2a2e6c944f98a/tools/native-shell/deb-wifi-b) differs from the tested unit and drop-ins. Keep the working setup until the candidate is qualified.

## Installation recorded on 20 December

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

## Historical build and flash

On the PC: `bash tools/native-shell/build-combined.sh` (needs the producer artifact in `ART` and firmware staged on the host), then `fastboot flash boot_a <image> && fastboot --set-active=a`, then `bash tools/native-shell/push-modules` to install the full module set. `RELEASE=1` builds drop the lab root shell on USB serial and the ramdisk SSH.

Experiments: `EXTRA_PATCHES=...`. Hardware video: source `tools/native-shell/iris/options.sh` ([how](handoffs/oneli-iris.md#select-it)). Wi-Fi debug: `EXTRA_CONFIG="CONFIG_ATH11K_DEBUG=y CONFIG_DEV_COREDUMP=y"`.

See [tools/native-shell/README.md](../tools/native-shell/README.md) and [NATIVE_SHELL.md](NATIVE_SHELL.md).

## Historical recovery procedures · owner only

A stock wipe destroys user data. These procedures are preserved for context and are outside the current queue.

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

[Historical working notes](native-status.md) · [20 December engineering record](https://github.com/Drzet/razr2022_nuc/blob/8d6882976a8f5101d7744a95c1e2a2e6c944f98a/docs/native-status.md).

## Open items

[Current priorities and deferred hardware](NEXT_TASKS.md).
