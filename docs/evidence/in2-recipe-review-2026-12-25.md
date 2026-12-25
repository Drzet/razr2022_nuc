# in2 recipe, review of `1a41ec10` · 25 December 2026 · Astra

**The recipe is right. Its check is not good enough to guard a build.** Offline, no kernel built.

## Recipe, checked independently

| Check | Result |
|---|---|
| All 66 in1 patches, settings, build scripts, `init.c` against `aff3d0f7`, the commit of the installed image | identical |
| Patches on a fresh copy of Drzet/linux 6ae44419 | 66 apply for in1, 68 for in2. The sources differ in the two device tree files only |
| Both device trees compiled here, `check-recipe` with both | PASS, exactly three properties |
| GPIO114/115 | no user left, not in `gpio-reserved-ranges` |
| Settings after `olddefconfig` (without the producer's config, which is not here) | only the name and `RTC_HCTOSYS` with its device change |
| NTP writing the clock (`RTC_SYSTOHC=y` stays on) | harmless: the driver returns -ENODEV and the kernel stops trying [read in the source] |

## What `check-recipe` lets through

Each case was made on purpose. All of these end with `RESULT: PASS`, exit 0. Cases 1 to 8 pass without DTBs and with the two good ones.

| # | Sabotage |
|---|---|
| 1 | supply voltage of the inner panel changed in an in1 patch |
| 2 | inner touch patch replaced by the word "garbage" |
| 3 | fold line patch replaced by "garbage" |
| 4 | fold line patch keeps the wrong bus (`cci2` instead of `cci3`) |
| 5 | inner touch driver switched off in the in1 recipe |
| 6 | one display patch missing, another listed twice |
| 7 | a default patch missing in `build-combined.sh` |
| 8 | clock service does nothing |
| 9 | DTB: `cci1` active and sleep pins swapped, so the ultrawide's bus would be pulled down in use |
| 10 | DTB: `cci1` sleep state empty |
| 11 | DTB: ultrawide, or the whole display, off in both trees |

Caught as they should be: broken clock restore, ultrawide or `cci1` off in in2 only, in1 given twice.

**Why:** it compares in2 with the in1 recipe of the same checkout, not with the installed in1. It looks at patch names, not contents. The DTBs are optional and nothing ties them to the checkout. For `cci1` it checks that the two properties changed, not to what.

## Beyond the check

- **Clock over a power-off cannot be tested in one RAM start.** After a power-off the phone starts in1 from `boot_a`, which has no clock.
- **The clock service costs 5.0 s at every start of a kernel without the clock** (measured here with stand-in files: 50 tries, before `sysinit`). A RAM trial and in1 share one root file system, so in1 would get it too.
- `tools/sensors/sensor-check`, named for the fold test, is not on `claude/inner-touch`. It is on `claude/rotation-button`.
- `rotation-install go` and `rotation-button update` refuse any kernel but in1. Harmless, both are installed already, but they cannot repair anything under in2.
- in1 pulls the fold line up while the ultrawide's bus is awake and down when it sleeps. in2 sets nothing, so the firmware's setting stays [INFERRED].

## Reference values

SHA-256 over the 66 patch hashes in build order, one per line: `fffdb4e381ceea1f7fc70a86bda421023f94da4772c50df29caa138f645560fd`. SHA-256 of the `EXTRA_CONFIG` text that in1's `options.sh` exports, without line end: `71eeff54be2bcde3763b9f20916675b4b243ce7fffbf7bebbd0c4afe587f0af0`.

# Delivery a to d, review of `8bc07f89` · 25 December 2026 · Astra

**Conditions met. The build and the RAM start released in item 2 may go ahead.** Offline, no kernel built.

| Run here | Result |
|---|---|
| `test-recipe` with two device trees compiled by Astra from a fresh 6ae44419 | everything wrong refused, all 11 cases above for the right reason, the good recipe passes |
| `test-trial`, `test-rtc.sh` | all as expected, pass |
| `check-recipe source` | recipe `89efb0d7b159d044e97f8a3defb2683b198898534b5ab3d305919c9a54f36712` |
| Files that `build-lynx.sh` takes from the repository | all pinned, `onelifb.ko` is compiled in the build |
| in1's own tools and patches since `f929659e` | unchanged |
| Read: build, session, installer, clock service | `boot_a` is written only in `install-in2`, behind the release file. in1's image and modules are checked before that. The way back removes the clock service |

**One trap, no reason to wait:** `try-in2 start` notes the start before `fastboot boot`. If that transfer fails, nothing has started, but the next `start` is refused. Such a failure does not use up the released start: delete `~/oneli/private/in2/started` and repeat.

**Only the real build shows:** `check-recipe build` with the two real images. If it stops there, the finished build is kept and only checked again after a correction.

# RAM start, review of `ccdca8ab` · 25 December 2026 · Astra

**in2 `b1cab736a82bcacae20668388f05f36004f1d69459e35047e662ade71408e7ef` released for `boot_a`** with `ce9769e27c765747a22cf7917f49445dc07325a6`. Basis: the results in the [handoff](https://github.com/Drzet/razr2022_nuc/blob/ce9769e27c765747a22cf7917f49445dc07325a6/docs/handoffs/oneli-in2.md), reported from cat5 and the phone. The raw logs are private on cat5 and were not read here.

- Every condition of c is met in one start. Clock against network time was not compared, no reason to wait: the service saves only when the time comes from the network.
- Changed after the start: `common.sh` and its test only. Recipe still `89efb0d7…`.
- That change decides by the wording of an error, and the tests use a stand-in for `camset`. Checked here with the **real** `camset` and a stand-in phone: right content, other content, and above all in2 in `boot_a` when the way back asks for in1, all answered rightly. A dead connection stops after five tries.
- `test-trial`: 59 cases as expected.
- Fold line: the reading of the pin as an output fits a line written by the sensor DSP. Not proven, and nothing in in2 uses it.
