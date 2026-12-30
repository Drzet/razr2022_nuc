# The phone · facts worth keeping

Motorola Razr 2022, `oneli`, XT2251-1, UK version. One line for each fact, with its source.

| Source | Means |
|---|---|
| **phone** | read or seen on the owner's phone, under Linux or stock Android |
| **board** | Motorola's [board device tree](https://github.com/MotorolaMobilityLLC/kernel-devicetree/tree/90fa7be1db5bd47202673d4431408659149a7359) `90fa7be1`, Android 12 |
| **display** | Motorola's [display device tree](https://github.com/MotorolaMobilityLLC/kernel-display-devicetree/tree/80b207bf) `80b207bf` |
| **camera** | Motorola's camera device tree and the stock package, which agree |
| **stock** | files of the stock package U2SLS34.1-42-14-11, Android 14 |
| **drawing** | Motorola's schematic `maven.cpm` rev 03, seen by the owner at DZKJ. A reference design, not proof for this board |
| **driver** | Motorola's published drivers, [motorola-kernel-modules](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules) `e9dd9c32` or `kernel-msm` `9511d6b2` |
| **guess** | concluded, not shown |

## Board and chip

| Fact | Source |
|---|---|
| Snapdragon 8+ Gen 1, SM8475, Motorola calls it "cape". 4 small cores, 3 large, 1 very large | phone |
| Board revision PVT, `hwrev 0xC000`. Of Motorola's overlays the DVT2a and PVT ones fit it, for sound `dvt1b`. Never take rails from the EVT1 files | phone, board |
| Memory: 8 GB, five areas with gaps, 7.1 GB usable. Linux has 4 GB of zram with `lzo-rle`, zstd is not built in | phone |
| Storage: UFS 3.1, 256 GB, Micron `MT256GAXAT4U31` | phone |
| **GPIO 28 to 31 and 36 to 39 belong to the secure side.** Touching them resets the phone. 36 to 39 are the fingerprint sensor's bus | phone, stock tree |
| The bootloader hands over with the picture on, both panels, picture memory at `0xb8000000` | phone |
| The bootloader sets `console=null` and the governor `performance`, and 512 bytes of `rng-seed` | phone, bootloader |
| The kernel is loaded at `0xa8000000` | phone |
| Start reason: `0x4000` reboot, `0x8000` watchdog, `0x20000` kernel panic, `0x100000` long press. **`0x4000` also follows a firmware reset** | bootloader, phone |

## Storage layout

| Fact | Source |
|---|---|
| `boot_a` is `sdd23`, 96 MB, start image version 4. `vendor_boot_a` `sdd25`, `dtbo_a` `sdd26`, slot b on `sdf` | phone |
| Debian is on `userdata`, `sde31`, ext4 with the label `oneli-linux` | phone |
| `modem_a` is `sdd19`, ext4, read only: firmware for the DSPs, graphics, decoder, Wi-Fi board data. The start program mounts it at `/mnt/fw` | phone |
| `super` is `sde30`: Motorola's vendor files, among them those of the sensors and mixers | phone |
| Slot a has to be marked as started well, or its attempts run out. `oneli-ab-successful.service` does it | phone |

## Supplies

Values are what is asked for, not measured.

| Rail | Setting | Who uses it | Source |
|---|---|---|---|
| BOB | 3.320 V | storage (L7B), USB and DisplayPort (L2B), radio (L7E), cameras, fingerprint (L9C) | drawing, our tree |
| S10B | 1.8 V | radio I/O, USB repeater, PS5169, flip battery's chips | board, drawing |
| S11B | 0.97 to 1.17 V | radio, L5B, L1B | our tree |
| S12B | 1.35 to 2.02 V, stock starts at 1.256 | radio, L9B, L10C, camera cores | board, our tree |
| S1C | 1.9 to 2.02 V | radio, L8C | our tree |
| S2E, L7E | 1.01 V, 2.8 V | radio only | our tree |
| L5B, L10C | 0.88 V, 1.2 V | PHYs of storage, USB, PCIe, DisplayPort | board |
| L7B, L9B | 2.504 V, 1.2 V | storage | board |
| L2B | 3.07 V | USB repeater, AUX switch | board, drawing |
| L8C | 1.8 V | PS5169 | board |
| L2C, L3C | 1.8 V, 3.0 V | outer panel and its touch | display, board |
| L11C, L12C | 3.0 V, 1.8 V | inner panel and its touch. L11C only on this board revision, others use L13C | board |
| L9C | 3.304 V, **16 mV below BOB** | fingerprint | board, phone |
| L6C | stock allows up to 3 V, **set it to exactly 1.8 V** | microphones | board |

BOB is fed from `B_PLUS`, the battery line. There is no fixed 3.7 V supply (drawing). Inputs of the L rails: L1C and L12C, L2C and L8C from S1C. L3C to L7C, L9C, L11C and L13C from BOB. L10C from S12B. L1B and L4B, L3B and L5B from S11B. L2B and L7B from BOB. L6B, L9B and L10B from S12B (drawing).

## USB-C, dock, DisplayPort

| Fact | Source |
|---|---|
| Type-C, power and role are handled by the ADSP (UCSI over pmic-glink). It works here, unlike on the Xiaomi thor | phone |
| USB 2 repeater NXP `PTN3222BUK`, I2C 0x4f. Reset is **PM8350C GPIO7**, not the main chip's GPIO7 | drawing, board |
| USB 3 redriver Parade PS5169, I2C 0x30, direction on GPIO91 | board |
| AUX switch `WAS7227Q-10/TR`: GPIO2 low = on, GPIO71 = turned. Off is 1 and 0 | drawing, driver |
| DisplayPort with pin assignment D: two lanes, 5.4 Gbit/s each, and USB 3 beside them | phone |
| Owner's dock: hub `35d6:2510`, network RTL8153, HDMI. It restarts its hub after changing to DisplayPort | phone |
| Through the dock 4.4 V and about 1 A reach the battery, from the same charger directly 8.6 V and 1.9 A | phone |

## Inner screen

| Fact | Source |
|---|---|
| CSOT NT37701A v2, 1080 x 2400, DSI0, four lanes, 800 Mbit/s each, command mode, compressed (DSC 1.1, one slice of 1080 x 12) | phone, display |
| Enable lines GPIO107, then 106. Brightness 0 to 3515 | display. The order is a guess |
| Compression ranges: Motorola's ordinary table, "3" in our driver. 0 garbles, 1 and 4 give thin lines | phone, twice |
| Status `0x9c` = awake and on. **It does not mean that a picture can be seen** | phone |
| Mounted upside down: KDE turns it by 180 degrees | phone |
| KDE scale must divide both sides: 1.25, 1.5, 2 or 2.5. 1.9 leaves a flickering line | phone |
| Name: `DSI-1` since in1 | phone |

## Outer screen

| Fact | Source |
|---|---|
| BOE 2.69 inch, 800 x 600, DSI1, two lanes, command mode, not compressed | phone, display |
| 573 of the 600 lines can be seen: 16 hidden at the hinge, 11 at the cameras. It always needs all 600 | phone |
| 480 Mbit/s per lane. Motorola uses 394, that gave 44 pictures a second here | phone |
| Reset GPIO123, enable 128 and 127, refresh signal 87. Brightness 0 to 255 | display |
| "Bottom" is toward the cameras. Panel turned by 180 degrees, its touch is not | phone |
| Name: `DSI-2` since in1, `DSI-1` before | phone |

## Touch

| | Inner | Outer | Source |
|---|---|---|---|
| Chip | Goodix GT9916P, firmware `0c00021d` | Parade TMA525B, firmware 1.10 | phone |
| Bus | I2C SE4 `990000`, 0x5d, GPIO16 and 17 | I2C SE13 `a94000`, 0x24, GPIO48 and 49 | board |
| Interrupt, reset | GPIO21, GPIO20 | GPIO85, GPIO126 | board |
| Area | 8640 x 19200, 69 x 154 mm | 800 x 573, 57 x 41 mm | phone |

The outer touch shares its serial block with the fingerprint sensor's secure bus. Both at once worked (phone).

## Fold line and sensors

They hang on the sensor DSP (SLPI), not on a Linux bus. Bus numbers are the DSP's own.

| Part | Address, interrupt | Mounting x, y, z | Source |
|---|---|---|---|
| Motion chip 1, TDK `icm4x6xa`, display half, **the default** | I3C 1, 0x68, 12 | -x, +y, -z | stock |
| Motion chip 2, TDK `icm4x6xx`, other half | I3C 1, 0x69, 15 | +y, +x, -z | stock |
| Compass MEMSIC `mmc56x3x` | I2C 2, 0x30 | -x, -y, +z | stock |
| Light and proximity AMS `tmd2712`, `tcs3720` | I2C 2 and 4, 0x39, 14 and 60 | | stock |
| Hall switch "Flip" | 23 and 13 | | stock |
| Two body sensors Semtech SX937x | 0x2c, GPIO66 and 118 | | board |

- **GPIO115: 0 open, 1 closed.** The DSP writes it (guess, from three facts). The first value after a start can be wrong. Read it "as is", never as an input, never with a pull (phone).
- Matrix for the desktop: `-1,0,0; 0,-1,0; 0,0,1`. Upright gives 0.25, 9.19, 3.35 (phone).
- Light, compass and proximity were never read.

## Cameras

| | Ultrawide | Main | Inner, parked |
|---|---|---|---|
| Sensor | Hi1336, 0x20, chip ID 0x1336 | OV50A, 0x10, 0x5041 | OV32C4C, 0x10, 0x3243 |
| Link | D-PHY, 4 lanes, CSIPHY 4 | C-PHY, 3 trios, CSIPHY 1 | D-PHY, 4 lanes, CSIPHY 2 |
| Bus | CCI1 M1 | CCI0 M1 | CCI0 M0 |
| Clock, reset | MCLK4, GPIO108 | MCLK2, GPIO117 | MCLK1, GPIO24 |
| Lens | DW9800, 0x0c | AK7377, 0x0c | none |

- Source: camera, ID of the rear ones also phone. The inner one refuses its address, cause unknown. Its memory chip on the same bus needs only 1.8 V: try that first.
- Supply chip WL2864C. Main camera asks BOB for 324 mA, ultrawide 258 mA (camera).
- **Stabiliser DW9781C, 0x72: leave it without power.** Both published drivers can erase its firmware at start (driver).
- Both rear cameras need `rotation = <270>` (phone).

## Keys and rear light

| | |
|---|---|
| Power, volume down | PMK8350, `pon_pwrkey` and `pon_resin` |
| Volume up | **PM8350 GPIO 6**, active low, pull-up, 15 ms, wakes the phone. Motorola: `cape-oneli-common-overlay.dtsi`, `cape-pmic-overlay.dtsi` |
| Volume keys when folded | Motorola swaps the two by GPIO115, the fold line. Not done under Linux |
| Rear light | one LED on **channel 1** of the PM8350C, for flash and torch. Motorola: `cape-camera-sensor-oneli-common.dtsi`, `flash0` and `torch0` |
| Its limits at Motorola | torch 500 mA, flash 1500 mA for 1280 ms, the general values of `pm8350c.dtsi`. The level of Motorola's torch button is not known |
| Under Linux up to `margay3` | the driver refuses the torch altogether, not only above 5 mA. From `margay4` it allows 200 mA, and up to 500 mA for three minutes. Our button uses 200 mA only. **The current must count in steps of 12.5 mA**, in the driver's 5 the LED stays dark without a fault |

## Fingerprint

| Fact | Source |
|---|---|
| FPC sensor at the side, interrupt GPIO40, reset GPIO42. The exact type is not known | board, phone |
| Pictures and matching stay in the secure side, application `fpctzapp64` from the phone's own `modem_a` | phone |
| Loading and reading work through mainline's `qcomtee`. Saving a finger also needs `qseecom` for `keymaster64` 4.1 | phone |
| Saving wrote one permanent entry into the storage's protected memory (RPMB), uid `0x4f4e4501`. Its secret is on cat5 and in `/var/lib/oneli-fingerprint`. **If it is lost, a second entry is needed** | phone |

## Sound

| Fact | Source |
|---|---|
| Two amplifiers WSA8835 on SoundWire `3250000`. Address 1, GPIO1: earpiece, top. Address 2, **GPIO88**: loudspeaker, bottom | stock, phone |
| Three digital microphones: use inputs 1, 3 and 5. Each pair 0/1, 2/3, 4/5 holds the same one twice, 6/7 is silent | phone |
| Sound part of the DSP: version 2.5.0, 48 kHz | phone |
| DisplayPort sound: ADSP port `DISPLAY_PORT_RX_0`, memory stream 0x1801 | phone |
| No headphone socket, codec WCD938x switched off | stock tree |

## Batteries

| | Main | Flip | Source |
|---|---|---|---|
| Type | NM50, 2788 mAh typical, 2660 rated | NM40, 712 mAh | stock, phone |
| Learned | 1776 mAh | 414 mAh | phone, October |
| Gauge | BQ27426, run by the ADSP | BQ27426, I2C 0x55 on `988000` | phone |
| Charger | PM8350B, run by the ADSP | SGM41516D, 0x6b, enable PM8350C GPIO2, active low | board, phone |
| Highest voltage | 4.40 V in Motorola's driver, 4.316 V read under Linux | 4.48 V, at most 1214 mA | driver, phone |

- The packs are joined by PM8350B GPIO1 and GPIO3, both unused under Linux (board). Drawing: switch WS4695C, U900.
- The flip pack rests under Linux: 0 mA, enable line on, charge bit off, settings left by Android (phone, 138 readings on 22 December).
- **If the flip charger ever loses its settings, it starts with 2040 mA, 1.7 times the allowed current** (driver).
- "Charging" is not proof. The sign of the current is: on cat5 the pack was drained at 250 to 280 mA with that status (phone).

## Temperature

| Sensor | Where | Source |
|---|---|---|
| 32 zones | inside the chip | phone |
| `msm_therm`, `schg_therm`, `chg_therm`, `wifi_therm`, `cam_therm` | PM8350 THM1 to THM5. **`cam_therm` reads 60 to 63 °C without heat, ignore it** | board, phone |
| `quiet_therm`, `xo_therm`, `conn_therm` | PM8350B GPIO2, PMK8350 THM1, PM8350B THM4 (perhaps not fitted) | board |
| Power chips | show 37.0 °C below 95 °C: a placeholder | phone |

Motorola's limits by estimated surface temperature (stock, `thermal-engine-oneli.conf`). Linux has none of them:

| Estimate | CPU 0 to 3 | CPU 4 to 6 | CPU 7 | Graphics |
|---|---|---|---|---|
| 40 °C | | 1651 MHz | 1402 | |
| 41 °C | | | | 580 MHz |
| 42 °C | 1440 | 1440 | 1286 | |
| 43 °C | | | | 439 |
| 44 °C | | | | 364 |
| 45 °C | | 1210 | off | |
| 46 °C | | | | 324 |

Estimate = 19 % msm + 24 % schg + 18 % chg + 14 % wifi + 26 % from two radio sensors that Linux cannot read. Charging is reduced from 36 °C. The flip pack from 45 °C.

Full build with 4 jobs on 23 December (phone): chip 95.5 °C, estimate 50.7 °C, flip pack 43.2 °C, main pack 39.0 °C, both kinds of large cores slowed down.

## Radio

| Fact | Source |
|---|---|
| Wi-Fi and Bluetooth WCN6855 hw2.1, stock calls it QCA6490. PCIe0, `17cb:1103`, 5 GT/s, one lane | phone |
| Pins GPIO80 (Wi-Fi on), 81, 82, 204. Bluetooth on UART20 | our tree, phone |
| Two antennas, about 10 dB apart | phone |
| Amplifier: the board file is fixed to "epa", so S3E is most likely not needed | driver, guess |
| Modem runs in trials with Motorola's files from `persist`. Data over 4G and 5G through IPA v5.1. eSIM in slot 2, **it needs the NFC chip's power** (NXP at I2C 0x28, pin 34) | board, owner |

## Graphics and video

| Fact | Source |
|---|---|
| Adreno 730v3, chip `0x07030002`. Mesa calls it 725, that is right. Up to 900 MHz | phone |
| Decoder Iris2 at `aa00000`, firmware `vpu20_4v.mbn` from the phone's `modem_a` | phone |

## Serial console, never used

GPIO26 sends, GPIO27 receives (`99c000`, UART7), 115200. Two bare pads of about 0.5 mm on the side opposite the chip, at the corner of the small tab with the horizontal connector. Tab pointing up: **left receives, right sends** (board pictures, names not confirmed). No protection, voltage not measured, 1.8 V expected. Connect ground and the sending pad first.

## Sister phones to look at

| Project | Chip, phone | Licence as seen |
|---|---|---|
| [royka1/diting-ubuntu](https://github.com/royka1/diting-ubuntu) | SM8475, Xiaomi 12T Pro. Most useful | kernel patches GPL-2.0 |
| [denialwm/linux-perpetua](https://github.com/denialwm/linux-perpetua) | SM8475: Nothing Phone 2, ASUS Zenfone 9 | GPL-2.0 |
| [yzddmr6/linux-sm8450-liuqin](https://github.com/yzddmr6/linux-sm8450-liuqin) | SM8475, Xiaomi Pad 6 Pro | GPL-2.0 |
| [aaronsb/sm-x800-linux](https://github.com/aaronsb/sm-x800-linux) | SM8450, Galaxy Tab S8+. Sensors, cameras | GPL-2.0 |
| [fotlim/xiaomi-thor-mainline](https://github.com/fotlim/xiaomi-thor-mainline) | SM8475, Xiaomi 12S Ultra | **none: read only, copy nothing** |
