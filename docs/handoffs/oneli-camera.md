# Oneli cameras · 22 December 2026

**Offline work complete, hardware untested. No image has been captured yet.** Optional candidate for the rear ultrawide (Hi1336) on `claude/oneli-camera`, based on `claude/native-shell` 7f6612e (contained in main b4e0fc0; default patches and build scripts are the same there). The default build, the default patch list and the shared scripts are unchanged.

**For Astra:** please review the shared parts (board patch 0008, `camcc_sm8450` patches 0001 and 0002, votes on S12B, BOB, L5B and L10C) and release the hardware session. [NEXT_TASKS](https://github.com/Drzet/razr2022_nuc/blob/b4e0fc0531fbc3286e854f7bda5f637333eebe6d/docs/NEXT_TASKS.md) currently releases no trial, and this one must not be mixed with the cold-start work (see Risks). Nothing below has been run on the phone.

## Which cameras oneli has

| | Rear main | Rear ultrawide | Inner (selfie) |
|---|---|---|---|
| Sensor (stock module name) | OV50A, Sunny (`mot_oneli_ov50a_sunny`) | **Hi1336, Q-Tech** (`mot_oneli_hi1336_qtech`) | OV32C4C, Q-Tech (`mot_oneli_ov32c4c_qtech`) |
| Control bus | CCI0 master 1 | CCI1 master 1 | CCI0 master 0 |
| CSIPHY | 1 | 4 | 2 |
| MCLK, pin | MCLK2, gpio102, 24 MHz | MCLK4, gpio104, 24 MHz | MCLK1, gpio101, stock 19.2 MHz |
| Reset | gpio117 | gpio108 | gpio24 |
| I/O 1.8 V | WL2864C LDO7 | LDO7 | LDO7 |
| Analogue 2.8 V | gpio122 switch | LDO3 | gpio121 switch |
| Core 1.1 V | gpio120 switch | LDO1 | LDO2 |
| Lens, stabiliser | lens + OIS on LDO6/LDO5, types unknown | DW9800-type, 0x0c, LDO4 | none in the stock tree |
| I2C address, link | unknown (siblings: 0x10, three C-PHY trios) | 0x20, four D-PHY lanes [INFERRED] | 0x10, four D-PHY lanes [INFERRED, weak] |

The camera power chip is a Willsemi WL2864C at 0x29 on QUP SE19 (gpio72/73), fed by S12B and BOB, with gpio11 held low. CSIPHY supplies are L5B and L10C. No pin overlaps with Bluetooth, Wi-Fi, USB or display.

- Wiring: Motorola [kernel-camera-devicetree](https://github.com/MotorolaMobilityLLC/kernel-camera-devicetree), `cape-camera-sensor-oneli-common.dtsi`, blob a9a0e0dd, the same in 15 branches from Android 13 to 16. This replaces "cameras: no DT" in the hardware list.
- Names: file list of the stock vendor image in the [public oneli dump](https://dumps.tadiphone.dev/dumps/motorola/oneli/tree/vendor/lib64/camera).
- Stock conflict: the ultrawide's pin group names gpio119, while the line that stock toggles is gpio108. The candidate uses 108.

**Why the ultrawide first.** It has the best evidence. The stock files of the Q-Tech Hi1336 on two other SM8475 Motorolas (ThinkPhone, razr 40 ultra; TheMuppets, read locally, nothing committed) agree on address, lanes, D-PHY, 24 MHz, power order and lens. The ThinkPhone's EEPROM driver has the same name as oneli's. With the phone closed this camera is next to the cover screen and faces the user. The selfie sensor's link type cannot be told from public sources, because Motorola wired its sister sensor both ways.

## What is in the branch

| Patch (`tools/native-shell/patches/camera/`) | Source | Change |
|---|---|---|
| 0001, 0002 camcc: park clocks, retain registers | diting 0055, 0056 (aaronsb/sm-x800-linux) | none |
| 0003 CAMSS for SM8450 | diting 0057 (aaronsb) | none |
| 0004 WL2864C regulator | Motorola GPL driver, motorola-kernel-modules 3be22185 | rewritten on current helpers |
| 0005 Hi1336 driver | tables: Motorola GPL kernel-mtk 33b8398c, af627d7a and mtkcam af772d38; structure: diting s5k4h7 / s5kjn1; registers: aaronsb hi1337 | new |
| 0006 OV32C4C driver | tables: kernel-mtk af627d7a (`mot_dubai_ov32c`) | new |
| 0007 dw9719: I/O supply; runtime PM fix; a silent lens no longer hides the camera | upstream driver | small |
| 0008 board: power chip, ultrawide, lens, CAMSS | Motorola tree above | new |
| 0009 board: inner camera, **off by default** | Motorola tree above | new |

Sources used: royka1/diting-ubuntu e6dca265 (GPL-2.0), aaronsb/sm-x800-linux 6f324854 (GPL-2.0), Motorola repositories (GPL-2.0). `gen-tables.py` regenerates both table files. Diting's C-PHY series (0070 to 0073) applies to this baseline but is left out: it is only needed for the main camera, or for the selfie camera if that turns out to be C-PHY.

Modes: 2104x1560 and 1920x1080 at 30 fps (1080p accepts 60), 4208x3120 at 30 fps. Userspace: Debian 13's own libcamera 0.4.0 plus one patch (gain, black level, pixel size). The version stays the same, so PipeWire's plugin and applications are not rebuilt. The software ISP does the colour processing.

## Evidence so far (no phone involved)

- Patches rebuild the tested source tree exactly (tree e262d4ad without, 14ccf875 with the inner camera). The four Iris patches still apply on top.
- Compared with the default build, the device tree gains only camera nodes and enables `cci1` and `i2c19`.
- Emulation in QEMU with KASAN and lock checking (`camera/emul`): the real drivers against register models of the power chip, sensors, lens, clock and reset. Passed: supply order and voltages, no access to an unpowered sensor, all modes, frame timing, live exposure, gain and frame length, power-down, and a lens that does not answer.
- Registers left by the running driver against the stock ThinkPhone file: of 1001, one unexplained difference in 4208x3120 (0x1042, phase detection) and one in 1080p (0x0b04). The rest is exposure, gain and stream state set by the test. The 2104x1560 mode has no stock counterpart; it comes from another Q-Tech Hi1336 phone.
- CI, all on GitHub: [emulation, bindings and board check](https://github.com/Drzet/razr2022_nuc/actions/runs/51102903371) passed at cfa61fa. In [run 51096385088](https://github.com/Drzet/razr2022_nuc/actions/runs/51096385088) at 79d6d85, the full combined build with the owner's script and the Debian packages passed. That run is marked failed because its emulation job stopped on a missing QEMU ROM; the first link is the fixed rerun, with the same kernel patches.

| Artifact (run 51096385088, kept until 22 March 2027) | Content | SHA-256 of the ZIP |
|---|---|---|
| `oneli-camera-kernel-evidence` (17566180981) | Image, 405 modules, config, log. **Not for flashing**: built without the local GPU and Bluetooth firmware | `076566fcf30954c1470817c487cd86547e958e13cbd62cc45b176213afface61` |
| `oneli-camera-libcamera-arm64` (17563782590) | libcamera 0.4.0-7+oneli1 packages, checked next to PipeWire on Debian 13 | `be391b18344b2413ae0a7b4014c6f55da541be3e877a26718e01723cade307ad` |

Release `7.3.0-rc6-dpdiag-camera1-g6ae444199945-dirty`, module build id fbfd5c2173696ec8442b024b2bf21687, Image SHA-256 accb488e9ec0b22208b770b5b77a2f5312d2225240bce547b98e8cf7f2578bdf. An owner build has its own hashes. No camera module is in the ramdisk's boot subset.
- The emulation found one real bug, now fixed in 0007: the upstream lens driver never switches its supply off on kernels without system sleep. oneli's configuration has system sleep, so only the test kernel was affected.

Emulation cannot show signal quality, real supply behaviour, CSIPHY and CAMSS on oneli, or a picture.

## Next step

[Owner runbook](../../tools/oneli-camera/README.md): build, RAM boot, test bars, first picture, libcamera, PipeWire, results table and rollback. Not to be started before Astra releases it.

The inner camera needs one fact first, the link type in the stock file. The runbook has read-only commands for it. They also confirm the ultrawide's address and lanes, so they are worth running before the first camera boot.

## Risks and limits

- **Keep it away from the cold-start trials.** Patch 0001 changes `camcc_sm8450`, a suspect there. While the camera drivers are held back, the kernel also keeps memory-bus votes at boot level, so idle power is higher until `oneli-camera up`.
- Lens bus, gpio11 polarity, address 0x20 and rotation 90 are [INFERRED].
- No autofocus: libcamera 0.4's software ISP has none. The lens is set by hand. Diting's autofocus is written for 0.7.0.
- No colour tuning or lens-shading correction. Expect weaker colours and dark corners. CPU load is unknown until step 6.
- Leaving the test pattern, flips and suspend are untested on hardware.
- Main camera (OV50A, C-PHY, stabiliser) is not started.
