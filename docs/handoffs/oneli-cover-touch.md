# Cover touch · handoff · 23 December 2026

**24 December · current candidate** — iris3-touch2 builds from iris3-cover3 with the DPU cleanup. New image, module and rollback names keep touch1 separate. No touch2 hardware result yet. Check screen timeout and the dock before considering installation.

- Astra requested the build and the RAM test against cover3, with screen timeout and dock reconnection. The owner relayed it on 24 December, 01:23. Her written queue (`97e1a4d`) still says that no touch2 hardware trial is released. The owner has not recorded a decision of his own yet. Neither build nor trial has been reported.
- Offline check of this candidate: all 29 patches apply, driver and device tree compile.
- `try-touch --record` notes taps, cover, monitor and display faults on the phone itself, because the dock and cat5 use the same socket. `--result` judges it: screen timeout, two monitor connections with touch used in each, no fault, no restart.
- **KDE wakes a dark screen on a double tap, not on a single one** (`DpmsInputEventFilter`, KWin 6.3.6, default `DoubleTapWakeup=true`).

## Historical touch1 results

**Touch on the cover screen works in KDE: every tap reaches the window at the right place** (`try-touch --desktop`: PASS, 22:01). RAM trial only, **not installed**: at that time a restart returned to iris3-cover2 `c67bb9ad`. Optional patch, the default build is unchanged.

| Tested on the phone | |
|---|---|
| Image | `oneli-shell-ec142735.img`, built on cat5 in 2 min, source commit in `~/oneli/shell/iris3-touch1.source`, full SHA-256 in `iris3-touch1.sha256` |
| Release | `7.3.0-rc6-dpdiag-iris3-touch1-g6ae444199945-dirty`, 402 modules |
| Against iris3-cover2 | one setting, one module (`cyttsp5`), 3 device tree nodes, 4 properties. Checked by `check-touch-image` |

## For Astra

1. **The merge installs nothing and changes no default.** All new files are in `tools/native-shell/optional/cover-touch`.
2. The patch needs the cover display patch before it. It extends `sm8475-motorola-oneli-cover.dtsi`, not the board file, so it does not touch the include line that camera and cover share. It takes QUP wrapper 1, SE13 and GPIO 48, 49, 85 and 126.
3. Before touch is installed for good: the open checks below, an install step (not written yet), and the image names in `install-monitoring` and the camera runbook, which expect iris3-cover2.

## Results on the phone

| Check | Result |
|---|---|
| Controller answers, driver loads by itself | yes |
| Two fingers at once, release | yes, 14 touches, none left hanging |
| Direction and position in KDE | right in all four corners and the middle |
| Resolution against the picture | equal, 800x573, no offset |
| **Not checked** | cover off and on by screen timeout, dock with monitor, long use, KDE's on-screen keyboard |

## Hardware, from Motorola's sources

| | |
|---|---|
| Bus | I2C, QUP SE13 (`i2c@a94000`), GPIO 48 and 49, address 0x24 |
| Interrupt, reset | GPIO 85 falling edge, GPIO 126 active low |
| Supplies | L3C 3.0 V, L2C 1.8 V, **both shared with the cover panel** |
| Chip's own data | protocol 1.6, firmware 1.10, config 0x000c, 800x573 points, 54.60x40.95 mm, 5 touches, no buttons |

No other enabled device uses these pins or this bus. Fingerprint, camera and flip battery patches do not touch them.

## Why the mainline driver is not enough

| Mainline `cyttsp5` | Motorola's driver for this chip | Patch |
|---|---|---|
| Knows "nothing to read" as 0 or 2, otherwise gives up | 0xFFxx from protocol 1.7 on | accepts both |
| Always sends the bootloader's start command, 20 ms after reset | waits 120 ms, asks which program runs, starts it only if needed | same as Motorola |
| Reports a lifted finger as touching | skips lift-off and proximity records | skips them |
| Fails if the chip reports buttons and the device tree has none | carries on | carries on |
| A late answer can end the next wait | separate states | wait is reset before each command |
| Writes a register number before each read | plain read | plain read |
| Reads its inversion setting before it knows the ranges, so an inverted axis gives negative values | does not apply | order corrected |

This chip speaks protocol 1.6, so the 0xFFxx value is a precaution here, not a proven need [INFERRED].

## Direction

Bottom of the cover is toward the cameras, and KDE's picture is that way up. The panel is mounted at 180 degrees, the digitizer is not: Motorola sets no flip for it. KWin turns touch together with the picture, so the driver has to turn both axes first (`touchscreen-inverted-x`, `-y`).

- **Withdrawn:** `b943951` to `bb2ed8d` turned only y, `6a47ea2` only x. Both came from a first corner test that did not say which way up to hold the phone. `--desktop` now says so and works out the setting itself.
- **Do not correct this touchscreen with `LIBINPUT_CALIBRATION_MATRIX` under KDE 6.3.** KWin 6.3.6 writes the matrix by columns and reads it by rows (`serializeMatrix`, `deserializeMatrix` in `src/backends/libinput/device.cpp`), so the offset is lost. Seen on the phone: every tap landed one screen height too low, and nothing reacted.
- KWin gives a touchscreen without a size to the internal output, here the cover, also with a monitor connected. Read in the source, not tried in the dock.

## Checked offline

- **Simulation** (UML kernel with lock checking, simulated chip after Motorola's protocol, [source](../../tools/native-shell/optional/cover-touch/simulation)). Nine start conditions: the patched driver starts in all nine, mainline in five. With mainline every lifted finger stays down until an empty report, patched it is released at once.
  - Mainline fails with: nothing waiting (new and old empty value), a second report waiting, buttons reported.
  - The simulation follows my reading of Motorola's code. It does not prove the behaviour of the real chip.
- arm64: driver and board device tree compile. All 28 patches apply on 6ae44419. Only new setting: `CONFIG_TOUCHSCREEN_CYTTSP5=m`.
- Device tree against the installed one: 3 nodes added, 4 properties changed.
- Inversion: simulated with corner taps, all nine start conditions repeated with it.

## Run on cat5

```
tools/native-shell/optional/cover-touch/build-touch
tools/native-shell/optional/cover-touch/try-touch
tools/native-shell/optional/cover-touch/try-touch --desktop
```

`try-touch` starts the image from RAM and does not write `boot_a`. `--desktop` needs a logged-in desktop. `--watch` shows raw values.

## Open

- **Screen timeout.** Touch keeps L2C and L3C on. The panel has switches of its own (GPIO 127, 128), so it should still go dark [INFERRED].
- Touch stays powered with the cover off, so a double tap should wake the desktop [INFERRED]. Motorola cuts its power then.
- Pull-up on GPIO 85 is [INFERRED], Motorola sets none.
- Motorola restarts the chip if it stops answering. Mainline does not, and neither does the patch.
- Inner touch (Goodix GT9916) is separate and unchanged.

## Sources

Motorola [touch device tree 90fa7be1](https://github.com/MotorolaMobilityLLC/kernel-devicetree/blob/90fa7be1db5bd47202673d4431408659149a7359/qcom/cape-oneli-touchscreen-overlay.dtsi) and [driver e9dd9c32](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/tree/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/input/touchscreen/parade_tma5xx_mmi), both GPL-2.0. Second reference for reports and the 0xFFxx value: [Zephyr TMA525B driver 5a8ad247](https://github.com/zephyrproject-rtos/zephyr/blob/5a8ad247450360f2059e88e2d2542eac74b53c87/drivers/input/input_tma525b.c), Apache-2.0, read only. KWin v6.3.6.
