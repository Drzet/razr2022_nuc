# Cover touch · handoff · 23 December 2026

**Touch works on the phone (RAM trial, build of `14c6025`, 21:15).** The controller is a Parade TMA525B, driver `cyttsp5` with corrections. Its touch is turned by 180 degrees against the picture. The correction is in the patch now, tested in simulation, **not yet on the phone**. Side project of the owner, no action for Astra yet.

## Hardware, from Motorola's sources

| | |
|---|---|
| Bus | I2C, QUP SE13 (`i2c@a94000`), GPIO 48 and 49, address 0x24 |
| Interrupt, reset | GPIO 85 falling edge, GPIO 126 active low |
| Supplies | L3C 3.0 V, L2C 1.8 V, **both shared with the cover panel** |
| Resolution | reported by the chip. The 880x1280 in Motorola's device tree is a template value |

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

## Result on the phone, `try-touch --watch`

**Words:** bottom of the cover is toward the cameras, and KDE's picture is that way up (owner, 21:48).

**Direction: turn both axes** (`touchscreen-inverted-x` and `-y`). Confirmed on the phone at 21:52 with `try-touch --desktop`: "the right setting for this phone: turn x and y". A KDE window received all five taps (448,68 / 26,56 / 36,316 / 433,325 / middle 252,183 of 485x348), with left and right exchanged and up and down right, as calculated for the build that turns only y. The build that turns both has not run yet.

- Motorola's device tree sets no flip for this digitizer (`cy,flags = <0>`), while it draws the picture turned by 180 degrees. So the raw values already match the picture, and KWin, which turns touch with the picture, needs them turned back first.
- 21:45, KDE's start button at the lower left was seen at the lower right. Calculated with only y turned: 760, 541 of 800x573. The same. The phone was most likely running the build of 21:33, which turned y.
- **Does not fit:** the corner taps of 21:15 (raw 688,94 / 80,97 / 66,532 / 728,555, asked for as top left, top right, bottom right, bottom left). They fit if left and right were exchanged while tapping. The order was never checked, so this list is not used as evidence any more.
- 14 touches, up to two fingers at once, every finger released.
- **Withdrawn:** builds from `b943951` to `bb2ed8d` (y only) and `6a47ea2` (x only).
- Range seen: x 25 to 781, y 9 to 568. This fits 573 reported lines without an offset [INFERRED]. Confirmed at 21:29 by the chip's own line: `protocol 1.6, firmware 1.10 config 0x000c, 800x573 points, 54.60x40.95 mm, 5 touches, 0 buttons`. Protocol 1.6 is older than the 0xFFxx value, so this chip should use the old empty value 2 [INFERRED].
- **Another mainline fault:** the driver reads its inversion setting before it knows the ranges, so an inverted axis gives negative values (simulated: 94 becomes -94). Corrected in the patch.

## Checked offline

- **Simulation** (UML kernel with lock checking, simulated chip after Motorola's protocol, [source](../../tools/native-shell/optional/cover-touch/simulation)). Nine start conditions: the patched driver starts in all nine, mainline in five. With mainline every lifted finger stays down until an empty report, patched it is released at once.
  - Mainline fails with: nothing waiting (new and old empty value), a second report waiting, buttons reported.
  - The simulation follows my reading of Motorola's code. It does not prove the behaviour of the real chip.
- arm64: driver and board device tree compile. All 28 patches apply on 6ae44419. Only new setting: `CONFIG_TOUCHSCREEN_CYTTSP5=m`.
- Device tree against the installed one: 3 nodes added, 4 properties changed.
- The inversion, with the four taps above, and all nine start conditions again with it.

## Run on cat5

```
cd ~/oneli/razr2022_nuc && git fetch -q origin && git checkout -q claude/cover-touch && git pull -q
tools/native-shell/optional/cover-touch/build-touch
tools/native-shell/optional/cover-touch/try-touch
tools/native-shell/optional/cover-touch/try-touch --watch
```

`try-touch` starts the image from RAM. `boot_a` stays iris3-cover2 `c67bb9ad`, a restart returns to it. The new modules get a directory of their own.

**In KDE, first build with a temporary correction, 21:33: every tap landed one screen height too low.** KWin logged positions of y 419 to 654 on a 348 high screen and found no window there. Cause: KWin 6.3.6 writes the calibration matrix by columns and reads it by rows (`serializeMatrix`, `deserializeMatrix` in `src/backends/libinput/device.cpp`), so the offset of an inverted axis is lost. It also turned one axis only, see above. The eight logged positions minus one screen height (347.3) are all on the screen.

- **Do not correct this touchscreen with `LIBINPUT_CALIBRATION_MATRIX` under KDE 6.3.** `try-touch --flip` did that and is removed. It left nothing behind: the rule was in `/run`, and KWin does not save values while loading.
- The next build turns both axes in the driver and needs no matrix. **Not yet run on the phone.**

## Still to check

1. Second build: `try-touch`, then `try-touch --desktop` (a full screen window that prints the touches it receives).
2. Cover off and on by screen timeout. Touch keeps L2C and L3C on. The panel has switches of its own (GPIO 127, 128), so it should still go dark [INFERRED].

KWin assigns a touchscreen without a size to the internal output, here the cover, also with the monitor connected (KWin source f9b25151).

## Open

- Touch stays powered with the cover off, so a tap wakes the desktop. Motorola cuts its power then.
- Pull-up on GPIO 85 is [INFERRED], Motorola sets none.
- Motorola restarts the chip if it stops answering. Mainline does not, and neither does the patch.
- Inner touch (Goodix GT9916) is separate and unchanged.

## Sources

Motorola [touch device tree 90fa7be1](https://github.com/MotorolaMobilityLLC/kernel-devicetree/blob/90fa7be1db5bd47202673d4431408659149a7359/qcom/cape-oneli-touchscreen-overlay.dtsi) and [driver e9dd9c32](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/tree/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/input/touchscreen/parade_tma5xx_mmi), both GPL-2.0. Second reference for reports and the 0xFFxx value: [Zephyr TMA525B driver 5a8ad247](https://github.com/zephyrproject-rtos/zephyr/blob/5a8ad247450360f2059e88e2d2542eac74b53c87/drivers/input/input_tma525b.c), Apache-2.0, read only.
