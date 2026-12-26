# margay2, kernel part · for Astra's review · 26 December 2026

Branch `claude/margay2`, from `claude/margay` `2d8041f8` (released `margay1`). Queue `856d0ad1`, task A. Offline only: **no image, no phone, nothing released.** Recipe `5d44a32c88a5359c9125d00e7480e4d58b267f712b6a8105d52b1986e4f841ee`: the 77 patches of `margay1` plus 13 in `tools/native-shell/optional/margay2`.

**Not complete:** B (built-in sound) is missing. The recipe number, the accepted list and the device-tree check change with it. There is also no RAM-start and no installation script yet, because the installed base and B were open.

## Please decide or note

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
./test-recipe OUT/margay1.dtb OUT/margay2.dtb    # 13 patches, order, voltage, the trap
./test-screen KERNEL
./test-parts KERNEL OUT/margay2.dtb              # brightness, early messages, storage
./test-checks                                    # "checks kernel" on a made-up phone
./test-build                                     # build-margay2 on a stand-in cat5
```

KERNEL is a git folder of Drzet/linux with `6ae44419`. All pass, and each contains the faulty versions that must be caught.

## Next

Review, then B's part into the same recipe, then RAM start with `checks kernel`: picture on the first start at attempt 1, memory still at its start request, 850 MHz with 416.
