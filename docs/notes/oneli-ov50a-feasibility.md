# Rear main camera (OV50A): feasibility · 22 December 2026

**Verdict: feasible, with every main part now covered by published code.** Still pictures and video without stabilisation need one new sensor driver, a small lens patch and a board patch. Active stabilisation is possible but should wait, because the published driver can erase the stabiliser chip's firmware.

Nothing here was run on the phone and no driver has been written. This branch is separate from the ultrawide candidate (`claude/oneli-camera`) and must stay out of its build.

## The hardware

Read from the stock files of the exact package (U2SLS34.1-42-14-11, [CI run](https://github.com/Drzet/razr2022_nuc/actions/runs/51110773596)) and Motorola's device tree. All on CCI0 master 1.

| Part | Fact |
|---|---|
| Sensor | OV50A, Sunny module, 0x10, chip ID 0x5041 at 0x300b, 24 MHz on gpio102, reset gpio117 |
| Link | **C-PHY, three trios**, CSIPHY1 |
| Lens | **AK7377**, 0x0c |
| Stabiliser | **DW9781C**, 0x72, firmware file `mot_dw9781c.prog`. The ThinkPhone uses a DW9784, so its notes do not apply |
| EEPROM | GT24P128E, 0x50 (calibration) |
| Supplies | I/O LDO7, core 1.1 V switch gpio120 (S12B), analogue 2.8 V switch gpio122 (BOB), lens LDO6, stabiliser LDO5 |
| Stock load requests | 680 mA from S12B, about 470 mA from BOB with lens and stabiliser |

## What exists

| Part | Source | State |
|---|---|---|
| C-PHY receiver | [diting](https://github.com/royka1/diting-ubuntu/tree/e6dca265ed0dc253b1ff2880064ba22cd1194d77) patches 0070 to 0073 | **Works on this SoC.** diting's main camera delivers exact colour bars and pictures at 4096x3072, 30 fps over three trios |
| | The same on our tree | Applies on top of the camera candidate without conflicts and compiles without warnings (W=1) |
| | Against Motorola's table for this PHY | All 156 values equal (`tools/oneli-ov50a/phycmp.py`) |
| | Upstream series ([v9](https://lkml.indiana.edu/2606.2/02435.html), resent in July 2026) | Covers Snapdragon 845. No SM8450 table. I found no merge |
| Sensor registers | [Motorola GPL driver](https://github.com/MotorolaMobilityLLC/kernel-mtk/tree/4cbe43fe20dc19b9c5218553468efb3b868567c5/drivers/misc/mediatek/imgsensor/src-v4l2/common/mot_aion_ov50a_mipi_raw) for a MediaTek phone | Complete for 24 MHz and C-PHY with three trios, the same as Oneli. Includes exposure, gain and frame length control |
| Linux driver for the sensor | none found | To be written, structure as our OV32C4C driver |
| Lens | [AK7377 proposal](https://patchew.org/linux/20251009-ak7377-driver-v1-0-29e4f6e16ed3@fairphone.com) for the mainline `ak7375` driver (Fairphone, October 2025, RFC) | 14 lines. Moves the lens, not tested with a sensor. Motorola's own driver confirms register 0 and mode register 2 |
| Stabiliser | [Motorola GPL driver](https://github.com/MotorolaMobilityLLC/kernel-mtk/tree/4cbe43fe20dc19b9c5218553468efb3b868567c5/drivers/misc/mediatek/lens/vcm/v4l2/mot_dubai_ak7377a) for AK7377 with DW9781 | Has start, on, off, tripod mode, gyro offset |

## Three findings that shape the work

**1. Use the published modes, not the stock ones.** The published modes run at 1.92 Gsym/s per trio. That fits diting's tables, which end at 2.5. Oneli's stock modes list a rate that works out to 2.79 [INFERRED from the pixel clock], which needs a further entry. Motorola's table has one, if it is ever wanted. The published 2048x1152 mode at 60 fps, slowed to 30, suits video calls. The full 4096x3072 is far too much for software processing.

One detail: Motorola's table has a finer step (4560) between two entries that diting kept. At 1.92 Gsym/s diting's code therefore picks the next one, which differs in one value per trio. If the link shows errors, add that step first.

**2. The published registers are close to Oneli's, not identical.** For 1080p, 4415 registers agree with Oneli's stock file and 36 differ, mostly clock and link settings, as expected for another rate. About 3500 of the start-up registers correct crosstalk between pixels. Motorola also ships the start-up table without them. They should only matter for the full 50-megapixel mode [INFERRED], so a first driver can leave them out.

**3. The stabiliser driver must not be copied as it is.** On every start, both published drivers compare the chip's firmware with a file. If the version, type or checksum differs, or the chip ID does not read back, they **erase and rewrite the chip's flash**. The MediaTek one also stores a gyro setting for another board. A failed write could leave the lens unusable, and the file is not redistributable.

| Stage | Stabiliser handling |
|---|---|
| First pictures | Do not talk to it. Whether the lens group then rests in the middle is unknown: pictures may be off-centre or slightly soft at one side |
| Second | Power LDO5, read chip ID and firmware version only. If it answers with the stock version, use the four published writes to start it and hold it centred |
| Later | Real stabilisation. Needs the gyro type and offset from the EEPROM. Little use for a phone lying still or on a stand |

No flash, erase or calibration-save command belongs in a Linux driver for this chip.

## Proposed order, if assigned

1. After the ultrawide has produced real pictures: it proves the power chip, clocks, CAMSS and libcamera that this camera shares.
2. Sensor driver from the published tables with 2048x1152 and 4096x3072, emulation test as for the other two.
3. Board patch with the C-PHY endpoint, plus diting 0070 to 0073 and the AK7377 lines. One optional build, off by default.
4. Test bars, then a picture, then the lens, then the read-only stabiliser check.

**Power:** 680 mA is the largest camera load on S12B, which also feeds Wi-Fi, Bluetooth and L10C. The power agent should see this before step 4.

**Unknown until tested:** signal quality at 1.92 Gsym/s on this board, the settle count (diting uses 29, Oneli's stock file says 25), lens rest position, picture orientation.
