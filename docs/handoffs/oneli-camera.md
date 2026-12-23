# Oneli cameras · 22 December 2026 · consolidated handoff

**Ultrawide-only session, updated on 23 December for the installed Iris2 desktop. It needs Astra's new release. No image has been captured yet.** The kernel patches are byte-identical to 9063764d, which Astra accepted.

| Pinned for the session | |
|---|---|
| Qualified base | `fc0797276f491e9c4a8a7024d95983ebd03048a9` |
| Camera commit | `1d00e18aa29719a1a1646470422912db7a3833fa` (later commits on the branch change documents only) |
| Installed desktop | Iris2 `oneli-shell-2ccb7fe8.img`, release `7.3.0-rc6-dpdiag-iris2-g6ae444199945-dirty` |

| Branch | Content |
|---|---|
| `claude/oneli-camera` | Ultrawide candidate, tools, this handoff, [owner runbook](../../tools/oneli-camera/README.md) |
| [`claude/oneli-ov50a`](https://github.com/Drzet/razr2022_nuc/blob/claude/oneli-ov50a/docs/notes/oneli-ov50a-feasibility.md) | Main camera study, separate from the candidate |

**Change of 23 December: the way to and from the actual desktop**

| Point | Result |
|---|---|
| Camera set | Unchanged, as asked in the [integration record](https://github.com/Drzet/razr2022_nuc/blob/main/docs/INTEGRATION-2026-12-23.md). The tools take the installed image as an argument. Only the runbook named 69a1eefa |
| Init | `init.c` is the same file (blob c14c1cfd) in the camera base, in the Iris2 build commit bbeecb84 and in main. Both images come from cat5, so the bytes should match. `build-set` proves it before the long build |
| Installed image | `camset installed` compares `boot_a` with the image file, before and after. Now also tested with an Iris-type image. The full SHA-256 of 2ccb7fe8 is not in the repository, so the runbook takes it from the file and requires the known first eight digits |
| Modules | Three separate directories: iris1, iris2, camera. `unpush` removes only the camera one |
| Return | `boot_a`, release, decoder check from main, and the health record made on Iris2 before the trial |
| New from the Iris log | A pushed module set was once lost because it was not on disk before fastboot. The runbook now runs `sync` and restarts cleanly. `camset phone` compares all modules after the start |
| Monitoring image (iris3) | If it is installed first, two values in the runbook change. The camera kernel lacks the flip battery bus, so the flip logger ends and the heat log warns that it stopped. That is expected |

**For Astra, two decisions:** release this session again, and decide whether step 5 may run before flip monitoring works. Step 5 is about 70 seconds of processor load in three parts, on a kernel that cannot read the flip battery. My proposal: allow steps 1 to 4 now, and step 5 only from a cool start (main battery at most 35 °C), as the runbook says.

**Conditions and where they are enforced**

| Condition | Enforced by |
|---|---|
| Init byte-identical to the installed image | Hard stop in `build-set` before the long build, and in `camset check` and `camset boot` |
| Both commits pinned | `build-set` takes both and refuses any other checkout |
| Ultrawide only | `build-set` refuses `CAMERA_FRONT=1`, `trial` refuses any other camera kernel |
| BOB at 3.320 V | `trial` reads it before the start and after each stage |
| No other experiment | `trial` stops if the fingerprint or Iris driver is loaded |
| Stop on restart or regression | `trial` writes each stage to disk before and after, and compares display, network, Bluetooth, USB, services and kernel faults with the installed system |

The inner camera follows after a successful session. OV50A development is approved and has not started. Stabiliser firmware stays untouched.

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
| Native ARM64 build with the owner's command, installing and removing the modules on a stand-in phone | [51147581423](https://github.com/Drzet/razr2022_nuc/actions/runs/51147581423) at 1d00e18, pass on `fc07972`: 405 modules, stamp 199d2c1ce9e1f35de55525ccd5e682ae, image 1feaa381. A changed module on the stand-in was detected. The init compiled separately equals the one in the image, and the init of b4e0fc0531 is refused |
| The same patches cross-built on the older branch base | [51114724487](https://github.com/Drzet/razr2022_nuc/actions/runs/51114724487), pass |
| Drivers in QEMU with KASAN and lock checks, bindings, board check, shared rails | [51114724714](https://github.com/Drzet/razr2022_nuc/actions/runs/51114724714), pass |
| Tools: 9 base and PID 1 cases, the real handoff with both `init.c` versions, 19 set cases, 28 capture cases, 16 trial cases, preparation and rollback | [51359099330](https://github.com/Drzet/razr2022_nuc/actions/runs/51359099330) at afe1bde, pass. The tools are the same in 1d00e18 |
| libcamera packages next to PipeWire | [Artifact 17563782590](https://github.com/Drzet/razr2022_nuc/actions/runs/51096385088/artifacts/17563782590), ZIP SHA-256 `be391b18344b2413ae0a7b4014c6f55da541be3e877a26718e01723cade307ad`, kept until 22 March 2027. That run's red mark comes from an older emulation job |

The CI image is **not for booting**: it has no GPU and Bluetooth firmware, and `camset boot` refuses it. The owner's build on cat5 is the one to test.

## 5. Main camera

**Feasible.** [Full study](https://github.com/Drzet/razr2022_nuc/blob/claude/oneli-ov50a/docs/notes/oneli-ov50a-feasibility.md).

- **C-PHY:** diting already gets correct pictures over three trios on this SoC. Its patches apply and compile on our tree, and all 156 values equal Motorola's table.
- **Sensor:** Motorola published a full GPL register set for the same clock and link. The Linux driver has to be written.
- **Lens:** a small AK7377 proposal for the mainline driver exists.
- **Stabiliser:** both published DW9781 drivers can erase and rewrite the chip's firmware at start. **They must not be copied.** First pictures should leave the chip alone.
- **Order:** offline development is approved. Its first test comes after the ultrawide works, because both share power chip, clocks and CAMSS.

## 6. Risks and limits

- Cold-start testing is closed. The six starts of 69a1eefa had no recorded Wi-Fi state. A restart during this session is a stop, not a cold-start result.
- The init comparison needs the same compiler and C library on cat5 as when the installed image was built. After a Debian update of either it stops. That should be reported, not worked around.
- The camera kernel still has `CONFIG_DMABUF_DEBUG=y`, like the default build. On this phone that made the graphics chip read empty pictures from other drivers' buffers. The session does not use the graphics chip, so it is not affected. A later desktop preview needs it off, as in Iris2, and therefore a new build.
- No autofocus and no colour tuning. CPU load and picture quality are unknown.
- After a login, WirePlumber can start before the camera devices are accessible (seen on diting). The runbook restarts it. A permanent solution comes after the trial.
- Emulation cannot show signal quality, real supplies, CSIPHY and CAMSS on Oneli, or a picture.
- My four camera workflows run on this branch only. For main they need the same triggers as in `astra/oneli-ci-continuity`.
