# Next desktop kernel margay1 · 25 December 2026

**Written and tested off the phone. No kernel image was built, nothing ran on the phone. No build released.** Branch `claude/margay` from main `09f28ce1`.

**For the short review: only 0005 is new.** Queue `68961ad7`, item 3. The rest was [accepted at `2144cdef`](https://github.com/Drzet/razr2022_nuc/blob/68961ad7d2ee4aec80a41c56fcafc0e2de21e8bd/docs/evidence/margay1-review-2026-12-25.md), recipe `4e126e4b`, patches 0001 to 0004 unchanged.

## What 0005 changed

- **Patch:** `rotation = <270>` instead of 90 for `ov50a` and `hi1336`, in `sm8475-motorola-oneli-camera-main.dtsi` and `-camera.dtsi`, which the oneli DTS includes. The inner camera's file is untouched.
- **`check-recipe`:** the new patch by content. In the finished image exactly these two values may differ, beside those of 0003 and 0004. `build-margay1` expects 77 patches.
- **`checks kernel` on the phone:** reads both values from the running device tree.
- **`try-margay1`:** the owner looks at both rear cameras in the camera app, phone upright. "Not upright" fails and names the camera.
- **A black ultrawide does not fail the start.** Snapshot asks for 1920x1080, and with the installed libcamera that picture is black for another reason (issue 36). It is noted, and the result says that its rotation is still open. With the package of item 8 installed first, both can be judged in one start.
- Not shown: that 270 is upright. Only the look can show it.

margay1 = the installed in3 (recipe `239be330`), unchanged, plus five patches, a new name and no other setting. 77 patches. Everything in `tools/native-shell/optional/margay1`. Default list, `build-combined.sh`, `build-lynx.sh` and the recipes of in2 and in3 are untouched.

| Patch | Does | Source |
|---|---|---|
| 0001 | Graphics: resets the chip after a switch between queues that never finished | own |
| 0002 | Inner panel: reports brightness commands that fail | own |
| 0003 | CPU capacities, `sm8450.dtsi` | diting 0102, byte for byte |
| 0004 | PCIe0 without L0s, driver and `&pcie0` of the oneli DTS | diting 0132, device tree part moved |
| 0005 | Both rear cameras turned by 180 degrees, `rotation = <270>` | own |

Recipe: `6e13ae17e6568b7e2af1df0ea33e7c73c475671ff2d24531cd1d2109c107e11d`

## Decided at the first review

Giving up the waiting job, the extra line in 0002, `g04` and `g05` out: accepted. The sound runs come before the installation, a RAM start may come earlier. **Open: the release of the build.** `build-margay1` refuses until the recipe number stands in `released-build`. `released-starts` is 0, `released-boot_a` is empty.

## Where the queue did not fit

- **`CONFIG_LOCALVERSION_AUTO` off is not enough.** The kernel then calls itself `7.3.0-rc6-margay1+`. `options.sh` also sets an empty `LOCALVERSION`. Shown with the kernel's own script.
- **"Covered by the module check":** the check counts only `.ko` files, and `build-lynx.sh` is pinned for in2 and in3. So the list is added after the build and `camset` checks it, on cat5 and on the phone.
- **`iris/check.py` also read the name.** It was not in the list.
- **"Look for the waiting job" leaves a gap:** if that job has finished late, there is none, and the driver would give up again. The reset now comes in any case.
- **Upstream, looked again:** Linus' tree at `a79543c10b20` (24 December, for 7.5) has a hang detector per queue. Its `recover_worker()` still looks only in the active queue and still leaves without a reset. No fix in diting `e6dca265` either.
- **The dark start:** the kernel's panel layer already logs a failed first brightness command ("failed to enable backlight"), and in3's log had no display error. So the report alone would probably have shown nothing. The extra line tells "never asked for light" from "asked and sent".

## Proven here

| What | How |
|---|---|
| 0001 | `test-switch`: the driver's real functions with a made-up chip. in3's code stops for ever with the messages of 18:10 and no `offending task`. With the patch 10 cases pass: old queue empty, old queue busy, finished just in time, finished late (3 ways), second fault (2 ways), stop bit, power that stays on. An ordinary hang runs step by step as before. 9 sabotaged versions caught |
| 0002 | `test-panel`: real functions. Same commands and return values as in3, 8 sabotaged versions caught |
| 0003 to 0005 | Compared by content: 8 CPU values, one name and two camera angles change in the whole device tree, no energy model. Values and `no-l0s` read again in Motorola's `90fa7be1`. Nothing in this repository matches the old compatible, and in our kernel source only the driver, its binding and `sm8450.dtsi` have it |
| Compiles | The five changed driver files alone, arm64 gcc 13, `W=1`: no warning. Device tree by the kernel's own build is byte for byte that of `make-trees` |
| Recipe | `test-recipe`: 27 wrong recipes and 26 wrong images refused |
| Tools and name | `test-tools`: 10 kernels against 6 tools, in1 to in3 as before. The old versions refuse margay1 |
| `boot_a` not readable | `test-tools`, `flashed()` of in2, in3 and margay1: stops. The old `camset` says "another content", as on 25 December 19:29. The fix is in `camset`, so all three have it |
| `oneli-thermal trace` | `test-checks`: right with 277, 832, 1024. Equal limit and request is never called throttling |
| Scripts | `test-trial`: 114 cases with a stand-in phone. 9 sabotaged scripts caught. The trial tests of in2 and in3 still pass |

## Only assumed

- That a failed switch looks on the phone as in the model. **It cannot be provoked there**, so a good RAM start does not prove 0001, only that it does no harm.
- That the reset repairs the chip. The recovery at 18:06 did, on in2 [one observation].
- CPU capacities on oneli: the numbers of diting. Our small cores may have another top clock, so only "rising, the last is 1024" is asked for.
- L0s errors on oneli: none on record. The check prints the link's error counter as a note.
- **0002 sees only errors of the phone's side.** The panel does not confirm the command. Reading the brightness back (`0x52`) would show it, but nobody has tried that on this panel. Proposal, not built.
- **`login-quiet`:** it masks the socket for the user `sddm` only. No log of the 17 lines is in the repository, so whether they stop is not known.
- The first full build with cat5's gcc.

## Known limits

- If the chip's start fails inside the recovery, it is repaired only by the next new job. The same holds for an ordinary hang today.
- A job that already runs after a late switch is given up as well.
- in3's full hash is only on cat5. The recipe knows its first 8 digits, `build-margay1` also compares cat5's own list and recipe number.

## Commands on cat5, after a release

| Command | Does |
|---|---|
| `build-margay1` | copies in3's kernel folder on cat5, builds, checks against in3, writes the list of features |
| `try-margay1 start` | one RAM start, then back to in3. New: name, list, capacities, PCIe0, brightness and cameras are checked without the owner. The owner looks at both rear cameras. The minute with small messages stays |
| `install-margay1 check, go, finish, back, status` | before `boot_a`: modules, then the camera program in `/opt/oneli-camera`, tried on in3, old one kept beside it. `back` gives in3, the new camera program stays because it knows both names |

`/lib/modules/7.3.0-rc6-margay1/oneli-features`: a line `release NAME`, then `has cameras`, `has decoder`, `has fold-line` and five more, read by `kernel-features` from the finished modules and device tree.

## Repeat the tests

`K` is a git folder of Drzet/linux with `6ae44419`, run in `optional/margay1`:

```
./make-trees K /tmp/dtb && ./test-switch K && ./test-panel && ./test-checks && ./test-recipe K /tmp/dtb/in3.dtb /tmp/dtb/margay1.dtb && ./test-tools /tmp/dtb/in3.dtb /tmp/dtb/margay1.dtb && ./test-trial
```

**Not run here:** `fold/test-fold` and `rotation/test-update`, they need KDE's KWin and Plasma. In both tools only the question about the kernel changed, `test-tools` covers that.

0089 (threaded NAPI) is not in, as the queue says: first the download with `ksoftirqd/0` in view.
