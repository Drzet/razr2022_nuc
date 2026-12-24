# Oneli cameras · 23 December 2026 · consolidated handoff

**24 December: the kernel with all three cameras has been compiled in full on the phone. Its final check is to be repeated with a corrected rule, see [second look](oneli-camera-native-build.md#24-december-finished-build-second-look-without-compiling). It has not been started yet, and no image has been captured.**

| Pinned | |
|---|---|
| Camera commit, built | `78f16fee78e22a82f9c0144489db627c664db2af` |
| Tools for check and session | `393999491183f5adf433727da1352803fd8581f2` (later commits change documents only) |
| Base | main `74a0e8e8f0848851303a187f4bee09b98ed826fa` |
| Installed desktop, recovery | Iris3-cover3 since 24 December, 00:29 |
| Desktop this kernel was made from | Iris3-cover2 `oneli-shell-c67bb9ad.img`, release `7.3.0-rc6-dpdiag-iris3-cover2-g6ae444199945-dirty` |
| New release | `7.3.0-rc6-dpdiag-iris3-cover2-camera3-…`, modules in a directory of its own |
| Fallback | camera2 on `fc079727`, tools `e8ccefa4`, runbook at [cc7cc18](https://github.com/Drzet/razr2022_nuc/blob/cc7cc18/tools/oneli-camera/README.md) |

- **Package T:** [build on Oneli, contract and native packages](oneli-camera-native-build.md). I do not depend on T for anything else.
- **Owner:** [runbook](../../tools/oneli-camera/README.md). Background on the main camera: [study](https://github.com/Drzet/razr2022_nuc/blob/claude/oneli-ov50a/docs/notes/oneli-ov50a-feasibility.md).

## For Astra: the points of 23 December

| Requested | Result |
|---|---|
| Port to the monitored cover desktop | `camera/options-desktop.sh` takes the desktop's own list and adds 18 camera patches. Nothing is copied, so the lists cannot drift apart |
| Reconcile the board includes | The camera includes now stand before the display block. All patches apply with and without the cover. This one line was the only overlap between both patch sets |
| Keep cover, both logs and decoder | `compare-desktop` stops the build if anything but the cameras changed in settings, device tree, ramdisk or modules. It also refuses a camera pin that another active device uses |
| Idle decoding before camera use | `trial` checks cover, both logs and the 5 second decode before the first camera and after the last |
| Recheck main camera supplies | **No change needed.** Voltages equal Motorola's. Motorola defines no mode or current threshold for S12B, so its 680 mA request has no effect in stock either. Our S12B request is at least 1.350 V, stock starts at 1.256 V. BOB is always in AUTO here, stock switches to it above 1 A. With the stabiliser off the main camera asks BOB for 324 mA, not about 470 |
| No full hosted build | None started. The hosted build workflow is removed from this branch |

**Still yours to decide:** release of the session for all three cameras (steps 1 to 4), and of step 5 after the monitoring logs are reviewed. In step 5 the tool starts below 40 °C and ends at 45 °C, and refuses to run without a flip battery reading.

| Question | Answer |
|---|---|
| Why is a joint test acceptable? | Only one camera streams at a time, and never beside the fingerprint sensor. At start the sensors are identified one after another |
| What if one camera is bad? | A silent sensor would hide all cameras. `oneli-camera up` sees which ones answer and starts the receiver without the others. A camera that fails later is noted and the next one runs |
| What ends the session for good? | A restart, a hang, a regression against the installed system, BOB off 3.320 V, a fingerprint driver, cover, logs or decoder not working, 45 °C on a battery, no camera found |
| Stabiliser firmware | Untouched. No driver, no node, supply off. The emulation fails if its address is ever used, and `compare-desktop` refuses a node |

**Conditions and where they are enforced**

| Condition | Enforced by |
|---|---|
| Init byte-identical to the installed image | `make-image` copies it from there. Hard stop in `camset check` and `camset boot` |
| Both commits pinned | `build-set` takes both and refuses any other checkout |
| BOB at 3.320 V | `trial` reads it before the start and after each stage |
| No other experiment | `trial` stops if the fingerprint driver is loaded. On camera2 also for the decoder |
| Stop on restart or regression | `trial` writes each stage to disk before and after, and compares display, network, Bluetooth, USB, services and kernel faults with the installed system |

**The way to and from the actual desktop**

| Point | Result |
|---|---|
| Init | Copied from the installed image, not compiled again. See the [change of 23 December](oneli-camera-native-build.md#change-of-23-december-2300-init-and-c-library) |
| Installed image | `camset installed` compares `boot_a` with the image file, before and after. Now also tested with an Iris-type image. Check the full image SHA-256 against `~/oneli/shell/iris3-cover2.sha256` on cat5 |
| Modules | The installed cover release, the rollback sets and camera3 have separate directories. `unpush` removes only the camera one |
| Return | `boot_a`, release, decoder check from main, and the health record made on Iris3-cover2 before the trial |
| New from the Iris log | A pushed module set was once lost because it was not on disk before fastboot. The runbook now runs `sync` and restarts cleanly. `camset phone` compares all modules after the start |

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
- **Inner camera.** D-PHY, so the existing driver fits and the C-PHY series is not needed. All 1154 shared start-up registers are equal. The mode differs mainly in clock settings, because the published table is for 24 MHz. The candidate supplies 24 MHz to match it.
- **Shipped device tree.** Three of four board entries equal the published source this work is based on, including the one used on this phone (index 3, October record). Entry 2 is an older board without the WL2864C power chip.

Still [INFERRED]: polarity of gpio11, rotation 90.

## 2. The six supplementary items

| Request | Result |
|---|---|
| Matched set instead of newest file | `camset` binds image, kernel release, kernel build ID, module archive and module stamp in one set file, and checks them on the host and on the phone. `boot` prints the fastboot command only after all checks |
| Strict capture | `raw` and `video` reject wrong formats on every pad, time limits, failed programs, missing, repeated or incomplete frames, uniform pictures, low frame rate and new kernel errors. 34 simulated cases, plus the real `v4l2-ctl` on the kernel's virtual camera |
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
| **BOB** 3.320 V | UFS VCC (L7B), USB and DP (L2B), radio (L7E) | ultrawide 258 mA, inner 53 mA, main 324 mA (472 with the stabiliser) | 520 mV above the 2.8 V camera supplies |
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

Optional patches in `tools/native-shell/patches/camera/`, selected by `camera/options-desktop.sh` (0001 to 0018) or, for the fallback, `camera/options.sh`. Default build, default patch list and shared scripts are unchanged. Main 74a0e8e8 is merged into the branch.

| Patch | Source | Change |
|---|---|---|
| 0001, 0002 camcc: park clocks, retain registers | diting 0055, 0056 | none |
| 0003 CAMSS for SM8450 | diting 0057 (aaronsb) | none |
| 0004 WL2864C regulator | Motorola GPL driver, motorola-kernel-modules 3be22185 | rewritten on current helpers |
| 0005 Hi1336 | Tables: Motorola kernel-mtk 33b8398c, af627d7a, mtkcam af772d38. Structure: diting s5k4h7, s5kjn1 | new |
| 0006 OV32C4C | Tables: kernel-mtk af627d7a | new |
| 0007 dw9719: I/O supply, runtime PM fix, silent lens tolerated | upstream driver | small |
| 0008 board: power chip, ultrawide, lens, CAMSS | Motorola [camera device tree](https://github.com/MotorolaMobilityLLC/kernel-camera-devicetree), blob a9a0e0dd | new |
| 0009 board: inner camera | same | new |
| 0010 to 0013 C-PHY in CAMSS | diting 0070 to 0073 (royka1) | none |
| 0014 C-PHY rate step 4560 | Motorola's CSIPHY v2.1.3 table | 3 of 25 values differ from the next step |
| 0015 CAMSS parameter `csiphy_ports` | own | leaves a silent sensor out |
| 0016 OV50A | Tables: Motorola kernel-mtk 4cbe43fe. Without its per-unit correction data | new |
| 0017 ak7375: AK7377 | upstream driver | small |
| 0018 board: main camera and lens | as 0008 | new |
| 0019 no `DMABUF_DEBUG` together with drm/msm | same effect as the setting in Iris2, without a change to shared scripts | one line, fallback only |

Base: Drzet/linux 6ae44419. References: royka1/diting-ubuntu e6dca265, aaronsb/sm-x800-linux 6f324854. Everything is GPL-2.0. Modes: ultrawide 2104x1560, 1920x1080 and 4208x3120, inner 3264x2448, main 2048x1152 and 4096x3072. Userspace: Debian's libcamera 0.4.0 plus one patch, same version, so PipeWire is not rebuilt.

**Evidence for this version**

| Check | Result |
|---|---|
| Patches | 18 default + 27 optional on 6ae44419, in build order: all apply. Without the camera ones the tree equals the desktop's |
| Settings, public part of the recipe | Against the desktop: release name, 5 sensor and lens drivers, WL2864C, V4L2 CCI helper, `UDMABUF`. Nothing else. CAMSS, CCI and camera clocks were on already. The private producer settings were not available here, the build repeats the comparison with them |
| Device tree | 43 camera nodes added. 4 devices switched on. Cover, sensors, flip bus and rails unchanged. 120,538 bytes, adapter limit 256 KiB. `compare-desktop` refuses a shared pin, a disabled cover, a changed BOB and a stabiliser node |
| Compile | Board file and all objects in media, regulator, Qualcomm clocks, I2C, panels, ADC and dma-buf. **No link, no modules, no image.** The same drivers linked in full on the older base (420 modules) |
| Shared rails | `rails.py` passes against the cover desktop, which already uses L5B and L10C for the panel |
| Emulation with KASAN and lock checks | 9 scenarios pass with the combined device tree. The driver files are byte-identical to the emulated ones |
| Tools | Set, capture, trial, PID 1 and native build tests pass, among them stop, resume, restart in between, changed input, changed installed image, warm battery, stopped log |
| Image | `make-image` on a ramdisk with folders, links and device nodes: order, modes and all files except modules as installed. **The real `c67bb9ad` is not available here**, `check` on the phone tests it first |
| Real recipe | The first part of the shared script ran here on the real kernel source up to the start of the compile: 45 patches, settings, checks |
| Downloads | Kernel source fetched for real. Nothing else is needed any more |
| Schemas | Unchanged: bindings pass. The CAMSS schema demands `clock-lanes`, which a C-PHY link does not have |
| **Not repeated** | The preparation and rollback run on Debian 13 ARM64, [passed](https://github.com/Drzet/razr2022_nuc/actions/runs/51359099330) for 1d00e18. Since then: two more drivers held back, one lookup rewritten |

Found while testing: the helper could report "no media device" at random, because `grep -q` closed a pipe early. With the long listing of a real phone this was likely. Fixed, and the simulated listing is now as long.

| Older evidence, still used | |
|---|---|
| libcamera packages next to PipeWire | [Artifact 17563782590](https://github.com/Drzet/razr2022_nuc/actions/runs/51096385088/artifacts/17563782590), ZIP SHA-256 `be391b18344b2413ae0a7b4014c6f55da541be3e877a26718e01723cade307ad`, kept until 22 March 2027. That run's red mark comes from an older emulation job |

The packages have no entry for the OV50A. By the source this gives a warning, and brightness control then works on raw values. So no new packages are needed for the first test.

My remaining four camera workflows start by hand only, so pushes to this branch cost nothing.

## 5. Main camera

- **Link:** C-PHY over three trios at 959.6 MHz link frequency. diting gets correct pictures this way on this SoC.
- **Sensor:** Motorola published the full register set for the same clock and link, from a sister phone. Oneli's own file confirms address, chip ID and link. In 1080p 4415 registers agree with it and 36 differ, mostly clock and link settings, because the published set uses another rate.
- **Unknown until the test:** signal quality on this board, the settle count (29 from diting, stock says 25), colour order, whether the test pattern control shows bars, picture noise without the per-unit correction data.
- **Stabiliser:** both published DW9781 drivers can erase and rewrite the chip's firmware at start. **They must not be copied.** Without power the lens group hangs loose, so pictures may be soft or move [INFERRED].

## 6. Risks and limits

- Cold-start testing is closed. The six starts of 69a1eefa had no recorded Wi-Fi state. A restart during this session is a stop, not a cold-start result.
- No autofocus and no colour tuning. CPU load and picture quality are unknown.
- After a login, WirePlumber can start before the camera devices are accessible (seen on diting). The runbook restarts it. A permanent solution comes after the trial.
- The inner camera's video may be too slow in software, because it always reads 8 megapixels. That is noted, not a failure of the session.
- Emulation cannot show signal quality, real supplies or a picture. That is what the session is for.
