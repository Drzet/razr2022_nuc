# margay2, kernel part · for Astra's review · 26 December 2026

Branch `claude/margay2`, on `astra/margay2` `566f3411`. Queue `78ca214`, "Kernel agent: finish `margay2`", items 1 to 5. Offline only: **no image, no phone, nothing released.** No new patches.

**Recipe `099f4d26c0d507c5e12675d9e5473471ce227f90761a46c15295c54c4ad79ab0`: 99 patches** (77 of `margay1`, 13 of `margay2`, 9 of the sound).

## What you have to fill in, in `tools/native-shell/optional/margay2`

| File | Content | When |
|---|---|---|
| `released-build` | the recipe number above | for the build |
| `released-starts` | `2` | for the two RAM starts |
| `released-boot_a` | the image's SHA-256, at least 8 digits. Second line `ram-start-accepted` only if you accept it without a PASS | after you have read the run |

## For the owner

```
tools/native-shell/optional/margay2/run-margay2 go           # build, both RAM starts, back to margay1
tools/native-shell/optional/margay2/install-margay2 check    # later, after your release: check, go, finish, back, status
```

## The five items

1. **Sound is in.** `build-margay2` wants exactly its 19 drivers, `check-recipe` compares the device tree by path, `kernel-features` and `checks` know `sound`. The stop on the crypto engine stays.
2. **`run-margay2`: one script.** It builds, makes both starts and goes back to `margay1`. A fault that does not endanger the phone is noted and the run goes on. After an interruption, `go` continues where it stopped. The summary always comes at the end.
3. **`install-margay2`:** way back is `margay1`, from any state.
4. **`one-run`** no longer installs build tools into cat5's own system.
5. **Start out of charging mode: repaired**, next section.

## Start out of charging mode

**Cause [SOURCE]:** 10 s after the last new driver the kernel stops waiting for missing parts. From then on, a device whose **power domain** is not there gets -110 and is never tried again. The camera buses need the domains of the camera clock driver, a module, and Debian does not load it first.

| Device | Needs | Now loaded first by |
|---|---|---|
| both camera buses | `camcc-sm8450` | `late-start` |
| camera interface | `camcc-sm8450` | `late-start` |
| video decoder | `videocc-sm8450` | `late-start`, had the same gap |
| display, graphics chip and its memory unit | `dispcc`, `gpucc` | the start program, as before |

- **The sound drivers are not affected** [SOURCE, and checked on `margay2`'s device tree]. None of them needs a power domain or memory unit from a module. For everything else, clocks, pins, supplies, the kernel waits without a limit. The queue suspected otherwise.
- **Repair: `late-start`**, one file in the phone's `/etc/modprobe.d` with the loading order. No patch, start program unchanged, no restart. **It helps `margay1` as well**, so it stays on the phone after the way back. `late-start remove` takes it away.
- **modprobe uses only the first such line for a driver.** The camera's own file already has one for `qcom_camss`. So this file sorts before it and repeats its content.
- **Test on the phone without a third start:** in the second start Debian is held back for 20 s, with the existing `handoff-delay`. That is longer than the kernel waits. `checks late` then wants all cameras and the decoder, and `try-sound check` covers the sound in the same state. The pause is taken off again right away, `run-margay2 back` does it too.
- **`check-late` in the build** stops if a later device tree adds a device that would be lost this way.
- [INFERRED] That the 20 s pause equals charging mode for the drivers. The rest of a charging start (screen, 22 minutes of charging) is not repeated.

## Noted earlier, all accepted by Astra

1. **D0108 as it is would crash the phone in the case it is meant for.** It hands a held message to a driver before its `probe`. `qrtr` checks for that, `pmic_glink`, `apr` and others do not [source]. 0010 therefore delivers after `probe`. It is the only diting patch here that is changed.
2. **The trap with `1700000.interconnect`, cause [source]:** the crypto engine `crypto@1dfa000` is on in the device tree and has no driver (`CRYPTO_DEV_QCE` not set). For B: sound does not touch it. Never switch the engine off in the device tree and never build its driver before M1 and M2 are in. Recipe check, build and phone check all stop on it.
3. **M3 needs a small driver patch as well (0012).** With voltage steps the storage driver picks the link speed from the clock and does not know 850 MHz.
4. **USB is not included.** Motorola asks NOM for USB at 200 MHz, nobody asks for it here. The queue names only the storage. One line, if you want it.
5. **M3 can cost warmth.** The storage asks for TURBO_L1 as long as it is awake at 850 MHz, and CX no longer goes below its lowest level. Motorola drops its request as soon as the clock is gated, our driver only when the clock steps down or the storage sleeps. `checks kernel` prints the level at rest.

## Patches

| | What | Origin | Proven here |
|---|---|---|---|
| 0001, 0002 | Display clock and its PLL left alone while the bootloader's picture uses them | D0105, D0106, unchanged | Host test: `margay1` gives the phone's message, both together do not, one alone is not enough |
| 0003 | Inner panel powered off once before its first start | own | Host test: first start is line by line `margay1`'s second attempt |
| 0004 | Brightness only while the panel is on, both panels | idea of D0133 | Host test at every wait of start and stop |
| 0005, 0006 | Graphics recovery | g04 = D0107, g05 = D0090, unchanged | Compiled |
| 0007, 0008 | Decoder: error state, bridge reset | D0130, D0115, unchanged | Compiled |
| 0009 | Temperature alarm reads the right table | D0082, unchanged | Compiled |
| 0010 | Early DSP messages kept | D0108, **changed** | Host test, diting's version as control crashes |
| 0011 | Failed display clocks passed on | D0112, unchanged | Compiled |
| 0012, 0013 | Core voltage for the storage: LOW_SVS at 75 MHz, TURBO_L1 at 850 MHz | own, levels from Motorola `9511d6b2` | Host test of the gears, device tree against `margay1`, path of the request read in the source |

D0113 is out, as agreed. The 12 changed driver files compile with `W=1` without a warning.

## Dark inner screen

**All first starts in the phone's log** (owner, 26 Dec 13:35): 31 since 24 Dec, **9 at attempt 1, 22 at attempt 2.** Times from before the clock worked (in2) can be wrong, and the lines do not name the kernel.

| Attempt | Starts (log time) | Picture |
|---|---|---|
| 1 | 25 Dec 19:01, in3 from RAM | **dark** |
| 1 | 26 Dec 06:53 or 06:57, `margay1` from RAM (its own log says attempt 1) | **dark** |
| 1 | 25 Dec 19:32, in3's first start from flash | no dark screen reported, login and checks passed |
| 1 | 24 Dec 23:06, inner touch from RAM | "worked at once" in its handoff, noted beside the status |
| 1 | the 5 others: 25 Dec 14:11, 21:29; 26 Dec 05:20, 07:04 and the other one of 06:53 and 06:57 | not recorded |
| 2 | 22 starts | none known to be dark |

- **Attempt 1 does not always mean dark.** The start of 25 Dec 19:32 very likely had a picture. So the missing power-off makes a dark start possible, not certain, and something else decides, not known what. All known dark starts came by `fastboot boot`.
- **The panel's power-off stays the best explanation [INFERRED]:** both dark starts are among the 9 without it, none among the 22 with it. By chance alone that would happen in about 8 of 100 cases, so it is a hint, not proof. With `margay1` a lost brightness command is ruled out.
- **One good RAM start of `margay2` proves little,** most starts were good before, too. What can be seen in the log at every start: "switched off once" and then attempt 1. Until now attempt 1 failed in 22 of 31. If `margay2` still needs attempt 2, 0003 does not do what it should.
- The clock patches remove a second fault, which was there in dark and good starts alike.
- Only a start on the phone can prove the fix. The driver cannot see a dark picture, 0x9c was there too. **The look decides.**

## Assumed, not shown

- That CX really follows the request. Only Linux' own request can be read on the phone.
- 0005 to 0009 and 0011: their faults were never seen on oneli.
- `read-votes` lists `state_synced` only for `soc@0/*`. The voltage controller sits one level deeper, so the reading does not include it. The comparison cites older notes with 1.

## Tests

```
cd tools/native-shell/optional/margay2
./make-trees KERNEL OUT                          # both device trees, without a kernel build
./test-recipe OUT/margay1.dtb OUT/margay2.dtb    # patches, order, voltage, sound, the trap
./test-screen KERNEL
./test-parts KERNEL OUT/margay2.dtb              # brightness, early messages, storage
./test-checks                                    # "checks kernel" and "checks late" on a made-up phone
./test-late                                      # loading order with the real modprobe, check-late on made-up trees
./test-build                                     # build-margay2 on a stand-in cat5
./test-run                                       # run-margay2 and install-margay2 on a stand-in phone
```

KERNEL is a git folder of Drzet/linux with `6ae44419`. All pass, and each contains faults that must be caught. In addition run, installer and their common part were damaged in 33 ways: 31 were noticed. The other two were duplicate checks where a second one still stopped the fault.

**Not shown:** the real build of all 99 patches, and everything on the phone. The changed drivers were compiled singly, without a warning.
