# Cover touch · handoff · 23 December 2026

**The controller is a Parade TMA525B. Linux has a driver for the family (`cyttsp5`) that needed corrections for this chip. Patch, build script and RAM trial are ready. Nothing has run on the phone.** Side project of the owner, no action for Astra yet.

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

## Checked

- **Simulation** (UML kernel with lock checking, simulated chip after Motorola's protocol, [source](../../tools/native-shell/optional/cover-touch/simulation)). Nine start conditions: the patched driver starts in all nine, mainline in five. With mainline every lifted finger stays down until an empty report, patched it is released at once.
  - Mainline fails with: nothing waiting (new and old empty value), a second report waiting, buttons reported.
  - The simulation follows my reading of Motorola's code. It does not prove the behaviour of the real chip.
- arm64: driver and board device tree compile. All 28 patches apply on 6ae44419. Only new setting: `CONFIG_TOUCHSCREEN_CYTTSP5=m`.
- Device tree against the installed one: 3 nodes added, 4 properties changed.
- **Not run:** the build script on cat5, the trial script, anything on the phone.

## Run on cat5

```
cd ~/oneli/razr2022_nuc && git fetch -q origin && git checkout -q claude/cover-touch && git pull -q
tools/native-shell/optional/cover-touch/build-touch
tools/native-shell/optional/cover-touch/try-touch
tools/native-shell/optional/cover-touch/try-touch --watch
```

`try-touch` starts the image from RAM. `boot_a` stays iris3-cover2 `c67bb9ad`, a restart returns to it. The new modules get a directory of their own.

## What the trial decides

1. Does the chip answer, and which resolution does it report (kernel line `cyttsp5 ... points`)?
2. Raw direction. The panel is mounted at 180 degrees and KWin turns touch with the picture. If the digitizer is mounted the same way nothing is needed, otherwise `touchscreen-inverted-x` and `-y` in the device tree.
3. Offset. The panel has 600 lines, 573 visible from line 16. If the chip reports 600 lines, touch is up to 16 lines off and needs a correction.
4. Cover off and on by screen timeout. Touch keeps L2C and L3C on. The panel has switches of its own (GPIO 127, 128), so it should still go dark [INFERRED].

KWin assigns a touchscreen without a size to the internal output, here the cover, also with the monitor connected (KWin source f9b25151).

## Open

- Touch stays powered with the cover off, so a tap wakes the desktop. Motorola cuts its power then.
- Pull-up on GPIO 85 is [INFERRED], Motorola sets none.
- Motorola restarts the chip if it stops answering. Mainline does not, and neither does the patch.
- Inner touch (Goodix GT9916) is separate and unchanged.

## Sources

Motorola [touch device tree 90fa7be1](https://github.com/MotorolaMobilityLLC/kernel-devicetree/blob/90fa7be1db5bd47202673d4431408659149a7359/qcom/cape-oneli-touchscreen-overlay.dtsi) and [driver e9dd9c32](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/tree/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/input/touchscreen/parade_tma5xx_mmi), both GPL-2.0. Second reference for reports and the 0xFFxx value: [Zephyr TMA525B driver 5a8ad247](https://github.com/zephyrproject-rtos/zephyr/blob/5a8ad247450360f2059e88e2d2542eac74b53c87/drivers/input/input_tma525b.c), Apache-2.0, read only.
