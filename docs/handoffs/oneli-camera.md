# Oneli cameras · 22 December 2026 · consolidated handoff

**Offline work complete. Hardware untested: no image has been captured.** This replaces the version Astra accepted at 9063764d. The kernel patches are byte-identical to that version, so the acceptance of 0001, 0002 and 0008 still applies.

| Branch | Content |
|---|---|
| `claude/oneli-camera` | Ultrawide candidate, tools, this handoff, [owner runbook](../../tools/oneli-camera/README.md) |
| [`claude/oneli-ov50a`](https://github.com/Drzet/razr2022_nuc/blob/claude/oneli-ov50a/docs/notes/oneli-ov50a-feasibility.md) | Main camera study, separate from the candidate |

**For Astra, three decisions:**

1. Release the hardware session after cold-start qualification, and name the qualified commit and image. The runbook has the values of the PID 1 candidate 69a1eefa, now installed on the phone, filled in.
2. Power: confirm "no camera and fingerprint session together" and leave BOB as it is for this trial (section 3).
3. Whether the main camera should be assigned after the ultrawide has worked (section 5).

## 1. What the exact stock package says

The full public package of the installed build (U2SLS34.1-42-14-11, hash from [RECOVERY](../RECOVERY.md)) was read on a CI runner. **No handset work is needed for this any more.** [Run 51110773596](https://github.com/Drzet/razr2022_nuc/actions/runs/51110773596) prints names, hashes, wiring facts and register addresses. No stock file or register value leaves the runner.

| | Rear ultrawide | Inner | Rear main |
|---|---|---|---|
| Sensor | Hi1336, Q-Tech | OV32C4C, Q-Tech | OV50A, Sunny |
| Address, chip ID | 0x20, 0x1336 | 0x10, 0x3243 | 0x10, 0x5041 |
| Link | D-PHY, 4 lanes | **D-PHY, 4 lanes** | C-PHY, 3 trios |
| Bus, CSIPHY | CCI1 M1, 4 | CCI0 M0, 2 | CCI0 M1, 1 |
| Clock, reset | MCLK4 24 MHz, gpio108 | MCLK1, stock 19.2 MHz, gpio24 | MCLK2 24 MHz, gpio117 |
| Lens, stabiliser | DW9800 at 0x0c | none | AK7377 at 0x0c, DW9781C at 0x72 |

What this settles:

- **Ultrawide.** Address, lanes, link, clock, power order and lens were inferred from sister phones and are now confirmed. The driver's tables against Oneli's own file: 997 registers equal in 4208x3120 and in 1080p. Three differ in each: exposure and frame length, which the driver controls, and one more (0x1042, 0x0b04). The 2104x1560 mode has no stock counterpart.
- **Inner camera.** D-PHY, so the existing driver fits and the C-PHY series is not needed. All 1154 shared start-up registers are equal. The mode differs mainly in clock settings, because the published table is for 24 MHz. The candidate supplies 24 MHz to match it. It stays off by default until the ultrawide works.
- **Shipped device tree.** Three of four board entries equal the published source this work is based on, including the one used on this phone (index 3, October record). Entry 2 is an older board without the WL2864C power chip.

Still [INFERRED]: polarity of gpio11, rotation 90.

## 2. The six supplementary items

| Request | Result |
|---|---|
| Matched set instead of newest file | `camset` binds image, kernel release, kernel build ID, module archive and module stamp in one set file, and checks them on the host and on the phone. `boot` prints the fastboot command only after all checks |
| Strict capture | `raw` and `video` reject wrong formats on every pad, time limits, failed programs, missing, repeated or incomplete frames, uniform pictures, low frame rate and new kernel errors. 28 simulated cases, plus the real `v4l2-ctl` on the kernel's virtual camera |
| Reversible Debian preparation | `oneli-camera-setup`: record, simulate, install, roll back, compare. On Debian 13 ARM64, packages, marks, groups and `/etc` were identical after rollback. Packages and edits of the owner made meanwhile survive |
| cat5 build and PID 1 integration | `build-set COMMIT DIR` lays the camera files over an exact qualified commit and refuses one without the PID 1 correction. `check-init` runs the real signal handler for this. Built natively on Debian 13 ARM64 on `fc07972` |
| Shared supplies | Section 3 |
| Exact stock configuration | Section 1 |

**Corrections after Astra's review of 96307e5f:**

- **PID 1 check.** It searched for `getpid() != 1`, which the uncorrected `main()` also contains, so it would have accepted main b4e0fc0531. Now `check-init` compiles the real `on_signal()` and calls it as PID 1 and as a child for SIGTERM, SIGUSR1 and SIGUSR2. b4e0fc0531 is refused, also by `build-set` itself before it creates anything. Four broken variants of the correction are refused too. The build made on `fc07972` was not affected.
- **CI run 51115098980**, two failures. The rollback stopped when no package had been added: a real bug, fixed in 62eeb2f. The virtual camera test lacked device permissions: a test fault, fixed in the same commit. Both jobs pass since ff6349b.

**Four things found on the way:**

- **Byte counts cannot reveal a cut-off frame.** The camss driver marks each buffer as full before the hardware writes to it. The check therefore looks for rows that were never written or are left from an older frame.
- **A RAM boot is not free of traces.** `oneli-up` copies the ramdisk's firmware into Debian. `camset` refuses to boot an image whose GPU or Bluetooth firmware differs from the installed one. The earlier statement that nothing stays was too strong.
- **`push-modules` takes the newest archive.** After a camera build in the usual folder it would have pushed the camera modules for the normal image. `build-set` therefore works in its own folder. I did not change the shared script. A proposal for its owner: take the image name as an argument.
- **`BASE` in the caller's shell changes the kernel configuration** of the shared build script without a word. The CI build got 1178 modules instead of about 400 that way. `build-set` clears all such variables.

## 3. Shared supplies, together with the fingerprint findings

Continues section 5 of the [fingerprint handoff](https://github.com/Drzet/razr2022_nuc/blob/abef954/docs/handoffs/oneli-fingerprint.md). All figures are requests from device trees and drivers, not measurements.

| Rail, our setting | Other users in Linux | Camera load (stock or driver request) | Margin |
|---|---|---|---|
| **BOB** 3.320 V | UFS VCC (L7B), USB and DP (L2B), radio (L7E) | ultrawide 258 mA, inner 53 mA, main about 470 mA | 520 mV above the 2.8 V camera supplies |
| **S12B** 1.352 V | Wi-Fi and Bluetooth, L10C | ultrawide 405 mA, inner 283 mA, main 680 mA | about 250 mV above the 1.1 V cores, 150 mV above L10C |
| **L5B** 0.880 V | UFS, PCIe and USB PHYs | 147 mA (UFS PHY: 213 mA) | same setting as stock |
| **L10C** 1.200 V | the same, plus DP | 24 mA (UFS PHY: 18 mA) | same setting as stock |

**Findings**

- The camera patches change no limit and no mode. They only add users. `rails.py` checks this on both built device trees and runs in CI.
- Closing the camera cannot switch these rails off: each keeps users outside the camera, above all UFS.
- The kernel does not raise BOB or S12B for the camera. The power chip driver declares no dropout, and the stock tree shows none either.
- S12B is 96 mV higher than stock's starting value of 1.256 V, so cores and L10C have more room than in the stock tree. Stock may raise it at run time [INFERRED].
- L5B and L10C stay in high-power mode. Their load figures have no effect in our tree.

**With the fingerprint sensor.** L9C (3.304 V) sits only 16 mV below BOB. The cameras do not use L9C, but their load steps on BOB could take that margin. The cameras themselves do not need a higher BOB.

| Proposal | Reason |
|---|---|
| No fingerprint sensor activity while a camera streams, in either first session | 16 mV margin against a 258 mA load step |
| Keep BOB at 3.320 V for the camera trial | No camera reason to change it. A change would affect UFS and needs its own cold-start test |
| If BOB is later raised to 3.416 V for the sensor: no objection from the cameras | Within stock's range for the same inputs, about 25 mW more loss with the ultrawide |
| Measure BOB and L9C with the ultrawide streaming, and S12B with Wi-Fi sending | Closes both open questions at once |

**Not found:** current limits of S12B and BOB, dropout of the WL2864C and the PMIC regulators.

## 4. The candidate

Optional patches in `tools/native-shell/patches/camera/`, selected by `camera/options.sh`. Default build, default patch list and shared scripts are unchanged. The branch merges without conflict with main b4e0fc0, `claude/init-handoff-race` and `claude/oneli-fingerprint`.

| Patch | Source | Change |
|---|---|---|
| 0001, 0002 camcc: park clocks, retain registers | diting 0055, 0056 | none |
| 0003 CAMSS for SM8450 | diting 0057 (aaronsb) | none |
| 0004 WL2864C regulator | Motorola GPL driver, motorola-kernel-modules 3be22185 | rewritten on current helpers |
| 0005 Hi1336 | Tables: Motorola kernel-mtk 33b8398c, af627d7a, mtkcam af772d38. Structure: diting s5k4h7, s5kjn1 | new |
| 0006 OV32C4C | Tables: kernel-mtk af627d7a | new |
| 0007 dw9719: I/O supply, runtime PM fix, silent lens tolerated | upstream driver | small |
| 0008 board: power chip, ultrawide, lens, CAMSS | Motorola [camera device tree](https://github.com/MotorolaMobilityLLC/kernel-camera-devicetree), blob a9a0e0dd | new |
| 0009 board: inner camera, off by default | same | new |

Base: Drzet/linux 6ae44419. References: royka1/diting-ubuntu e6dca265, aaronsb/sm-x800-linux 6f324854. Everything is GPL-2.0. Modes: 2104x1560, 1920x1080 and 4208x3120 at 30 fps. Userspace: Debian's libcamera 0.4.0 plus one patch, same version, so PipeWire is not rebuilt.

**Evidence**

| Check | Result |
|---|---|
| Native ARM64 build with the owner's command, installing and removing the modules on a stand-in phone | [51135831184](https://github.com/Drzet/razr2022_nuc/actions/runs/51135831184) at 20f9098, pass on `fc07972`: 405 modules, stamp 99b6db2ddd761a8e35a757e1e1ee1830, image 9b12ebe2. A changed module on the stand-in was detected |
| The same patches cross-built on the older branch base | [51114724487](https://github.com/Drzet/razr2022_nuc/actions/runs/51114724487), pass |
| Drivers in QEMU with KASAN and lock checks, bindings, board check, shared rails | [51114724714](https://github.com/Drzet/razr2022_nuc/actions/runs/51114724714), pass |
| Tools: 7 PID 1 cases, the real handoff with both `init.c` versions, 12 set cases, 28 capture cases, preparation and rollback | [51138630295](https://github.com/Drzet/razr2022_nuc/actions/runs/51138630295) at bf1c993, pass |
| libcamera packages next to PipeWire | [Artifact 17563782590](https://github.com/Drzet/razr2022_nuc/actions/runs/51096385088/artifacts/17563782590), ZIP SHA-256 `be391b18344b2413ae0a7b4014c6f55da541be3e877a26718e01723cade307ad`, kept until 22 March 2027. That run's red mark comes from an older emulation job |

The CI image is **not for booting**: it has no GPU and Bluetooth firmware, and `camset boot` refuses it. The owner's build on cat5 is the one to test.

## 5. Main camera

**Feasible.** [Full study](https://github.com/Drzet/razr2022_nuc/blob/claude/oneli-ov50a/docs/notes/oneli-ov50a-feasibility.md).

- **C-PHY:** diting already gets correct pictures over three trios on this SoC. Its patches apply and compile on our tree, and all 156 values equal Motorola's table.
- **Sensor:** Motorola published a full GPL register set for the same clock and link. The Linux driver has to be written.
- **Lens:** a small AK7377 proposal for the mainline driver exists.
- **Stabiliser:** both published DW9781 drivers can erase and rewrite the chip's firmware at start. **They must not be copied.** First pictures should leave the chip alone.
- **Order:** after the ultrawide works, because both share power chip, clocks and CAMSS.

## 6. Risks and limits

- **Keep it apart from the cold-start trials.** Patch 0001 changes the camera clock driver, a former suspect. Preparation adds a file to `/etc/modprobe.d`, which `cold-trial` compares, and a RAM boot uses a ramdisk log slot.
- The PID 1 correction passed [six of six cold starts](https://github.com/Drzet/razr2022_nuc/blob/cbeed37/docs/notes/init-handoff-race-2026-12-22.md) as image 69a1eefa. Its Wi-Fi state was not recorded and formal qualification is still open. Later commits on that branch, up to cbeed37, change no build input, so `fc07972` stays the right base. `build-set` checks how the handler behaves, not the compiled ramdisk program.
- No autofocus and no colour tuning. CPU load and picture quality are unknown.
- After a login, WirePlumber can start before the camera devices are accessible (seen on diting). The runbook restarts it. A permanent solution comes after the trial.
- Emulation cannot show signal quality, real supplies, CSIPHY and CAMSS on Oneli, or a picture.
- My four camera workflows run on this branch only. For main they need the same triggers as in `astra/oneli-ci-continuity`.
