# Housekeeping: the list, for Astra's answer · 26 December 2026

**Nothing is deleted or changed yet.** This file is the only new one. It covers every file in the repository except the inside of `tools/`, which is Part 3.

**Result:** of 198 files in `docs/`, 13 stay for now and 185 go, their facts first into `HARDWARE`, `LESSONS`, `BUILD`, `RECOVERY` or `STATUS`. All 18 workflows can go. 59 branches can go with one command.

**How it was checked:** openings of the documents, links between files, what scripts read, and every branch against main. The long files were **not** read in full yet. Each one is read before it goes, and a verdict can still change then.

## Please decide

1. **Start point.** `astra/cover3-integration` has only 16 commits of notes on an old base and lacks 256 commits of main, also `margay3`. So this branch is its head **plus** main `0ddc7be`, joined without a conflict. Agreed?
2. **Verdicts below:** agreed, or which lines not?
3. **`docs/NUC.md`, one file more than your target?** The two notes on cooling and on running without batteries are only on `claude/native-build`. They are the owner's goal and fit nowhere else.
4. **`kernel.config`.** Every build needs it, and it comes from a GitHub artifact that **expires on 18 March 2027**. After that nobody can build from an empty PC. `claude/release-audit` has the file, by its handoff identical byte for byte. I could not compare it, the download is blocked here. Proposal: the owner compares it with `~/oneli/dp-art2` on cat5, then it goes into the repository.
5. **No licence file, and no list of authors.** Origins stand only in the patches. Proposal: `CREDITS.md` with every source and author. The licence itself is the owner's choice.
6. **Frozen files name documents that go.** `margay2/accepted` names `margay2-review`, and `own-sound/released-mic` names a review. They stay as they are and the pointer is dead. Pointers in other scripts (`deb-kde`, `deb-wifi-b`, `build-lynx.sh`, `cover-wake.c`, `oneli-thermal`, `oneli-packs`, `followup-checks`) are corrected where the recipe number stays the same. Agreed?

## Top level and small folders

| File or folder | Verdict | Why |
|---|---|---|
| `README.md` | keep | rewrite: what it is, what works, map, three commands. Shows the state of 22 December |
| `AGENTS.md` | keep | cut to one screen, take over the few rules worth keeping from `docs/WORKFLOW.md` |
| `.gitignore` | keep | add `__pycache__` |
| `configs/README.md` | delete | says kernel source belongs in Drzet/linux, no longer true |
| `configs/baseline.json` | delete | October baseline. Read only by `scripts/build-baseline.sh` and one workflow, both go |
| `configs/accepted-*.json` | delete | October acceptance records, three files, no script reads them |
| `firmware/README.md` | merge into `docs/BUILD.md` | which firmware files are needed and where they come from |
| `firmware/inventory.template.json` | delete | empty template, never filled |
| `scripts/README.md` | delete | describes only the baseline build |
| `scripts/build-baseline.sh` | delete | builds plain upstream, not our kernel |
| `scripts/oneli_recovery.py` | keep | fetches and checks the stock package, for `docs/RECOVERY.md` |
| `scripts/oneli_vbmeta.py` | delete | AVB digest for the October boot trials |
| `scripts/oneli_native_check.py` | delete | same, layout check |
| `scripts/oneli_replay_test9.py` | delete | same. Reads `docs/boot/evidence/test9-newc.json`, they go together |
| `scripts/oneli_reservations.py` | delete | same. Reads `docs/boot/evidence/oneli-stock-composed-…json`, they go together |
| `scripts/oneli-retention.py` | delete | log retention test on stock Android, over |
| `scripts/oneli-swap-kernel.py` | delete | small helper of the December boot trials, nothing calls it |
| `tests/test_oneli_iris.py` | keep | tests tools that are in use |
| `tests/test_oneli_recovery.py` | keep | belongs to `oneli_recovery.py` |
| `tests/README.md` | delete | plan from October |
| `tests/procedures/` | delete | dock test plan from before the first picture |
| `tests/results/` | delete | two October baseline builds |
| `tests/templates/` | delete | form nobody fills in |

## `docs/`, top level

| File or folder | Verdict | Why |
|---|---|---|
| `docs/STATUS.md` | keep | rewrite as the one table |
| `docs/NEXT_TASKS.md` | keep | cut to open work. Finished items and release texts go |
| `docs/RECOVERY.md` | keep | rewrite. Today it is the December boot assessment. The steps that work are in `native-status.md` |
| `docs/HOUSEKEEPING.md` | delete at the end | this assignment |
| `docs/HOUSEKEEPING-LIST.md` | delete at the end | this list |
| `docs/README.md` | delete | index, replaced by the map in the top `README.md` |
| `docs/native-status.md` | merge into `STATUS`, `BUILD`, `RECOVERY`, `LESSONS` | state of 19 to 22 December, but the best text on start order, partitions and way back |
| `docs/HARDWARE_STATUS.md` | merge into `STATUS` and `HARDWARE` | third status file |
| `docs/PORTABILITY.md` | merge into `docs/BUILD.md` | setting up a new host. Most of it is about October tools |
| `docs/oneli-module-selection.md` | merge into `docs/BUILD.md` | why modules are left out. `build-lynx.sh` names it in a comment |
| `docs/sm8475-prior-art.md` | merge into `docs/HARDWARE.md` | keep the list of sister ports with licences, the rest is used up |
| `docs/oneli_schematic_evidence_2026-10-15.md` | merge into `docs/HARDWARE.md` | pins and nets with source |
| `docs/oneli_stock_android14_adb_hardware_capture_2026-10-11.md` | merge into `docs/HARDWARE.md` | what the real phone reports |
| `docs/displayport_oneli_aux_routing_2026-10-11.md` | merge into `docs/HARDWARE.md` | truth table of the AUX switch, GPIO 2 and 71 |
| `docs/power_oneli_regulators_2026-10-11.md` | merge into `docs/HARDWARE.md` | supplies and voltages |
| `docs/power_oneli_charging_protocol_2026-10-11.md` | merge into `docs/HARDWARE.md` | two batteries, charger protocol |
| `docs/razr2022_native_linux_hardware_database_2026-10-11.json` | merge into `docs/HARDWARE.md` | October inventory. Take over only rows that later work confirmed |
| `docs/tables/` | merge into `docs/HARDWARE.md` | seven CSV files of the same inventory, only linked from the index |
| `docs/usb_oneli_investigation_2026-10-11.md` | merge into `docs/HARDWARE.md` | USB chips and addresses only |
| `docs/razr2022_vpu_investigation_2026-10-11.md` | delete | decoder works, October research |
| `docs/razr2022_linux_audit_readme_2026-10-11.md` | delete | summary of the inventory above |
| `docs/oneli_reserved_memory_audit_2026-10-11.md` | delete | source comparison, the device tree has the result |
| `docs/postmarketos_review_2026-10-11.md` | delete | nothing was taken from it |
| `docs/sm8475_baseline_comparison_2026-10-11.md` | delete | choice of the October baseline |
| `docs/GCC_PHY_CLOCK_RECLASSIFICATION.md` | delete | settled warning, one line in `LESSONS` |
| `docs/DP_ALT_MODE.md` | delete | plan, the dock works |
| `docs/NATIVE_SHELL.md` | delete | first shell, 17 December |
| `docs/native-shell-patches.json` | delete | patch list of 17 December, nothing reads it |
| `docs/BUILD_CI.md` | delete | describes the baseline workflow |
| `docs/WIFI_REVIEW_2026-12-20.md` | merge into `docs/LESSONS.md` | why the Motorola board file is needed |
| `docs/WORKFLOW.md` | merge into `AGENTS.md` | policy, mostly October |
| `docs/ASSIGNMENTS.md` | delete | old packages |
| `docs/COORDINATOR_HANDOVER.md` | delete | coordinator note. Astra: anything you still need? |
| `docs/RECONCILIATION.md` | delete | branch ledger of 22 December |
| `docs/INTEGRATION-2026-12-23.md` | merge into `docs/LESSONS.md` | flip battery facts, the rest is settled decisions |

## `docs/`, folders that go as a whole

| File or folder | Verdict | Why |
|---|---|---|
| `docs/archive/` | delete | two rule files from before October 13 |
| `docs/history/` | delete | 44 files: old rounds, reviews, status until 18 December. Before that: search `STATUS-2026-12-18.md` and `STATUS-through-round50…md` for facts that are nowhere else |
| `docs/boot/` | delete | five JSON files of the boot trials, with the two scripts above |
| `docs/templates/` | delete | handoff form |
| `docs/releases/` | delete | release notes of alpha1, 19 December, outdated. New ones come with the release |

## `docs/evidence/`

| File or folder | Verdict | Why |
|---|---|---|
| `docs/evidence/kwin-crash-2-2026-12-26.md` | keep | open fault |
| `docs/evidence/outer-screen-with-monitor-2026-12-26.md` | keep | open fault |
| `docs/evidence/wifi-slow-2026-12-26.md` | keep | open: does it hold, `invalid ipcrouter packet` |
| `docs/evidence/margay2-loudspeakers-silent-2026-12-26.md` | keep | loudspeaker limits, loudness still open |
| `docs/evidence/margay3-2026-12-26.md` | keep | record of the installed kernel |
| `docs/evidence/votes-2026-12-26.md` | keep | the trap with `crypto@1dfa000` rests on it, `margay2/checks` names it |
| `docs/evidence/sister-ports-comparison-2026-12-26.md` | keep | source of open patches (M1, M2, M4, D0119 and others) |
| `docs/evidence/inner-screen-lines-2026-12-26.md` | merge into `docs/LESSONS.md` | repaired in `margay3` |
| `docs/evidence/camera-packages-2026-12-26.md` | keep until the camera run is reported | then two lines in `LESSONS` |
| `docs/evidence/gpu-dead-picture-2026-12-25.md` | merge into `docs/LESSONS.md` | cause known, repaired |
| `docs/evidence/dp-sound-2026-12-26.md` | delete | passed, one line in `STATUS` |
| `docs/evidence/margay2-run-2026-12-26.md` | delete | passed run |
| `docs/evidence/one-run-2026-12-26.md` | merge into `docs/LESSONS.md` | dark first starts from RAM |
| `docs/evidence/own-sound-review-2026-12-25.md` | merge into `docs/LESSONS.md` | microphone pairs, two silent loudspeaker runs |
| `docs/evidence/oneli-sensors-stock-facts-2026-12-25.json` | merge into `docs/HARDWARE.md` | the sensor table is what counts |
| `docs/evidence/oneli-fingerprint-stock-inventory-2026-12-22.json` | merge into `docs/HARDWARE.md` | 51 KB, chip and file names are enough |
| `docs/evidence/margay2-review-2026-12-26.md` | delete | review. `margay2/accepted` names it, see "Frozen files" |
| `docs/evidence/adsp-probe-review-2026-12-25.md` | delete | review or passed start, settled |
| `docs/evidence/fold-and-gmu-review-2026-12-25.md` | delete | review or passed start, settled |
| `docs/evidence/in2-recipe-review-2026-12-25.md` | delete | review or passed start, settled |
| `docs/evidence/in3-ram-start-2026-12-25.md` | delete | review or passed start, settled |
| `docs/evidence/issue36-review-2026-12-25.md` | delete | review or passed start, settled |
| `docs/evidence/margay1-review-2026-12-25.md` | delete | review or passed start, settled |
| `docs/evidence/margay2-release-review-2026-12-26.md` | delete | review or passed start, settled |

## `docs/handoffs/`

| File or folder | Verdict | Why |
|---|---|---|
| `docs/handoffs/2026-10-11-boot-followup.md` | delete | October, before the first start |
| `docs/handoffs/2026-10-11-boot-oneli.md` | delete | October, before the first start |
| `docs/handoffs/2026-10-11-vpu-hfi-audit.md` | delete | October, before the first start |
| `docs/handoffs/gpu-2026-10-11.md` | delete | October, before the first start |
| `docs/handoffs/usb_2026-10-11.md` | delete | October, before the first start |
| `docs/handoffs/2026-10-11-displayport-oneli.md` | delete | October, before the first start |
| `docs/handoffs/2026-10-11-power-oneli.md` | merge into `docs/HARDWARE.md` | supplies and battery wiring, if not in the two power files |
| `docs/handoffs/oneli-adsp-audio-race.md` | merge into `docs/LESSONS.md` | which race fixes helped and which did not |
| `docs/handoffs/oneli-adsp-probe.md` | delete | passed, one line in `LESSONS` |
| `docs/handoffs/oneli-camera.md` | merge into `docs/HARDWARE.md` | sensors, buses, supplies of all three cameras |
| `docs/handoffs/oneli-camera-apps.md` | delete | installed |
| `docs/handoffs/oneli-camera-desktop.md` | delete | installed |
| `docs/handoffs/oneli-camera-native-build.md` | delete | kernel build on the phone, over |
| `docs/handoffs/oneli-camera-packages.md` | keep until the camera run is reported | how the packages are built, then into `BUILD` |
| `docs/handoffs/oneli-camera-quality.md` | merge into `docs/LESSONS.md` after the run | why the picture jumped |
| `docs/handoffs/oneli-camera-run.md` | keep until the camera run is reported | the run of 27 December |
| `docs/handoffs/oneli-camera-touch.md` | delete | sessions of 24 December |
| `docs/handoffs/oneli-cold-start-prep-2026-12-22.md` | merge into `docs/LESSONS.md` | rail map and start order, the loops are repaired |
| `docs/handoffs/oneli-cover-display.md` | merge into `docs/HARDWARE.md` | panel, and the fault that kept both screens black |
| `docs/handoffs/oneli-cover-touch.md` | merge into `docs/HARDWARE.md` | touch chip and its oddities |
| `docs/handoffs/oneli-dp-audio-roadmap.md` | delete | done |
| `docs/handoffs/oneli-dp-sound.md` | delete | replaced by `oneli-sound` |
| `docs/handoffs/oneli-fingerprint.md` | merge into `docs/HARDWARE.md` | sensor, supply. The limit "15 wrong touches is no rate" into `STATUS` |
| `docs/handoffs/oneli-flipdiag-runbook.md` | merge into `docs/LESSONS.md` | one-time test, result in `INTEGRATION` |
| `docs/handoffs/oneli-fold.md` | merge into `docs/STATUS.md` | how the screens follow the fold |
| `docs/handoffs/oneli-in2.md` | merge into `docs/LESSONS.md` | fold line: read "as is", never as input |
| `docs/handoffs/oneli-in3.md` | delete | older kernel |
| `docs/handoffs/oneli-inner-display.md` | merge into `docs/HARDWARE.md` | panel and its start |
| `docs/handoffs/oneli-inner-lines.md` | merge into `docs/LESSONS.md` | why table 3 |
| `docs/handoffs/oneli-inner-touch.md` | merge into `docs/HARDWARE.md` | touch chip. Installed setup into `BUILD` |
| `docs/handoffs/oneli-iris-run-2026-12-22.md` | delete | day log |
| `docs/handoffs/oneli-iris.md` | merge into `docs/LESSONS.md` | what is proven, what is open (60 fps, 10 bit, colour) |
| `docs/handoffs/oneli-margay1.md` | delete | older kernel |
| `docs/handoffs/oneli-margay2.md` | merge into `docs/LESSONS.md` | late start of drivers, `crypto@1dfa000`, first start of the inner screen |
| `docs/handoffs/oneli-monitoring.md` | merge into `docs/BUILD.md` | what runs on the phone and where its logs are |
| `docs/handoffs/oneli-native-build.md` | merge into `docs/LESSONS.md` | building on the phone: heat, battery, why not |
| `docs/handoffs/oneli-one-run.md` | delete | one-time script |
| `docs/handoffs/oneli-own-sound.md` | merge into `docs/HARDWARE.md` | microphones and amplifiers, which input is which |
| `docs/handoffs/oneli-pack-telemetry.md` | merge into `docs/HARDWARE.md` | flip battery: gauge, charger, nothing in Linux manages it |
| `docs/handoffs/oneli-rtc.md` | merge into `docs/LESSONS.md` | why the clock needs a stored offset |
| `docs/handoffs/oneli-sensors.md` | merge into `docs/HARDWARE.md` | sensor table, order of starting. Crash of 25 December into `LESSONS` |
| `docs/handoffs/oneli-sound-bus.md` | merge into `docs/LESSONS.md` | bus must not sleep |
| `docs/handoffs/oneli-sound.md` | merge into `docs/LESSONS.md` | level limits 81 and 17 and why, mono as a local setting |
| `docs/handoffs/oneli-thermal.md` | merge into `docs/HARDWARE.md` | sensors and Motorola's own limits |
| `docs/handoffs/oneli-video-userspace.md` | merge into `docs/BUILD.md` | one paragraph, `tools/oneli-video/README.md` has the rest |
| `docs/handoffs/oneli-wifi-docked-2026-12-20.md` | merge into `docs/LESSONS.md` | which firmware files, in what order |
| `docs/handoffs/oneli-wifi.md` | merge into `docs/LESSONS.md` | power saving, `ipcrouter` |
| `docs/handoffs/oneli-wireguard-policy-routing-2026-12-21.md` | merge into `docs/LESSONS.md` | the setting that is needed |

## `docs/notes/`

| File or folder | Verdict | Why |
|---|---|---|
| `docs/notes/claude-2026-12-13.md` | delete | boot trials of mid December |
| `docs/notes/claude-2026-12-14.md` | delete | boot trials of mid December |
| `docs/notes/claude-2026-12-15-b.md` | delete | boot trials of mid December |
| `docs/notes/claude-2026-12-15.md` | delete | boot trials of mid December |
| `docs/notes/claude-2026-12-16-b.md` | delete | boot trials of mid December |
| `docs/notes/claude-2026-12-16-d.md` | delete | boot trials of mid December |
| `docs/notes/claude-2026-12-16-e.md` | delete | boot trials of mid December |
| `docs/notes/claude-2026-12-16-f.md` | delete | boot trials of mid December |
| `docs/notes/claude-2026-12-16-g.md` | delete | boot trials of mid December |
| `docs/notes/claude-2026-12-16.md` | delete | boot trials of mid December |
| `docs/notes/claude-2026-12-16-c.md` | merge into `docs/LESSONS.md` | what the bootloader leaves running |
| `docs/notes/claude-2026-12-16-h.md` | merge into `docs/LESSONS.md` | USB-C roles, Wi-Fi start |
| `docs/notes/claude-2026-12-18-i.md` | delete | first picture, over |
| `docs/notes/claude-2026-12-18-j.md` | merge into `docs/LESSONS.md` | why USB-C got stuck |
| `docs/notes/claude-2026-12-18-k.md` | merge into `docs/LESSONS.md` | Bluetooth address and firmware |
| `docs/notes/claude-2026-12-18-l.md` | merge into `docs/LESSONS.md` | three things the graphics chip needs |
| `docs/notes/claude-2026-12-18-m.md` | merge into `docs/LESSONS.md` | interrupts of the Wi-Fi link |
| `docs/notes/claude-2026-12-18-n.md` | merge into `LESSONS` and `RECOVERY` | **three partition layouts the bootloader refused** |
| `docs/notes/claude-2026-12-19-o.md` | merge into `docs/LESSONS.md` | slot retry counter, suspend never wakes |
| `docs/notes/hardware-todo-2026-12-18.md` | merge into `docs/HARDWARE.md` | only rows that are still open |
| `docs/notes/init-handoff-race-2026-12-22.md` | merge into `docs/LESSONS.md` | cause of the start loops |
| `docs/notes/reset-loop-review-2026-12-22.md` | merge into `docs/LESSONS.md` | early times in the journal are not real |
| `docs/notes/adsp-audio-race-full-2026-12-22.md` | delete | long form of the handoff |
| `docs/notes/iris-followups-2026-12-22.md` | merge into `docs/LESSONS.md` | Firefox, Vivaldi, 10 bit |
| `docs/notes/sm8475-ports-review-2026-12-22.md` | delete | replaced by the full comparison of 26 December |
| `docs/notes/uart-access-research-2026-12-14.md` | merge into `docs/HARDWARE.md` | where the serial pads are, untested |
| `docs/notes/zram-swap-2026-12-23.md` | merge into `docs/BUILD.md` | one setting |
| `docs/notes/minimal-profile/` | delete | proposal for the first start |
| `docs/notes/oneli-camera-session-2026-12-24.md` | delete | test session, passed or repaired |
| `docs/notes/oneli-camera-touch2-session-2026-12-24.md` | delete | test session, passed or repaired |
| `docs/notes/oneli-camera-video-session-2026-12-24.md` | delete | test session, passed or repaired |
| `docs/notes/oneli-touch-session-2026-12-24.md` | delete | test session, passed or repaired |

## Workflows

18, not 16. Nothing in `tools/`, `scripts/` or `tests/` reads them, except `build-baseline.sh`, which goes too. The scripts they call stay in `tools/`. Six of them still start by themselves on a push to main without `[skip ci]`.

| File or folder | Verdict | Why |
|---|---|---|
| `.github/workflows/arm64-baseline.yml` | delete | plain upstream build |
| `.github/workflows/oneli-camera.yml` | delete | camera kernel, cat5 builds |
| `.github/workflows/oneli-camera-emulation.yml` | delete | needs `tools/native-shell/camera/emul`, which stays |
| `.github/workflows/oneli-camera-stock.yml` | delete | read facts from the stock package, done |
| `.github/workflows/oneli-camera-tools.yml` | delete | tests can be run by hand |
| `.github/workflows/oneli-cat5.yml` | delete | build check, cat5 itself is the check |
| `.github/workflows/oneli-cover-display.yml` | delete | RAM image, installed long ago |
| `.github/workflows/oneli-fingerprint-inventory.yml` | delete | read facts, done |
| `.github/workflows/oneli-flip-owner-scan.yml` | delete | read facts, done |
| `.github/workflows/oneli-flipdiag.yml` | delete | one-time image |
| `.github/workflows/oneli-iris.yml` | delete | patch check, `iris/qualify.sh` does it locally |
| `.github/workflows/oneli-monitoring.yml` | delete | tests can be run by hand |
| `.github/workflows/oneli-monitoring-build.yml` | delete | older kernel |
| `.github/workflows/oneli-pack-telemetry.yml` | delete | offline check, done |
| `.github/workflows/oneli-sensors-stock.yml` | delete | read facts, done |
| `.github/workflows/oneli-thermal-stock.yml` | delete | read facts, done |
| `.github/workflows/oneli-thermal.yml` | delete | offline check, done |
| `.github/workflows/oneli-video-userspace.yml` | delete | **the only one that made a package in use** (`oneli6`). `tools/oneli-video/build-deb.sh` is the same build. Say in `BUILD.md` how to run it on cat5, then delete |

## `tools/`

Part 3 proposes these, nothing is touched now. Only what can already be said:

| File or folder | Verdict | Why |
|---|---|---|
| `tools/native-shell/__pycache__/` | delete | compiled Python, committed by mistake |
| `tools/power/` | delete | October source comparison, nothing calls it |
| `tools/qemu-real-placement/` | delete | December boot trials, nothing calls it |
| `tools/selector-replay/` | delete | same |
| `tools/oneli-camera/` | keep, locked | until the camera run is reported |
| `tools/fingerprint/` | keep | in use |
| `tools/fold/` | keep | in use |
| `tools/sensors/` | keep | in use |
| `tools/oneli-video/` | keep | decoder package |
| `tools/native-shell/` | keep | build, recipes, installers. In detail in Part 3 |

## Branches

79 beside main. **60 have no commit that main lacks.** One of them, `astra/margay3`, stays until the camera run is done, because cat5 runs from it. That leaves 59.

For the owner, **after Astra's answer**, in a checkout of this repository. It looks again at that moment, takes only branches that are completely in main, and skips one that has moved since. Tried on a copy: 59 deleted, 20 and main left.

```
git fetch -q --prune origin && git for-each-ref --merged origin/main --format='%(refname:lstrip=3) %(objectname)' refs/remotes/origin | grep -vE '^(HEAD|main|astra/cover3-integration|astra/margay3|claude/housekeeping) ' | while read -r b s; do git push -q --force-with-lease="$b:$s" origin ":refs/heads/$b" && echo "deleted $b"; done
```

The 19 others. "Tag" means: a tag `archive/…` first, then delete, so that links to its commits go on working.

| Branch | Own commits | Verdict | What is in it |
|---|---|---|---|
| `astra/cover3-integration` | 16 | keep | the queue. Should take in main |
| `claude/loudness` | 2 | keep | louder loudspeaker, new, open work |
| `claude/dock-reliability` | 2 | keep | 13 patches against the reset when docking with USB data waiting, and for four lanes. Never tried |
| `claude/gmu` | 3 | keep | graphics patches. 4 of 11 are in use, the ones for memory speed wait |
| `claude/cover-hwinfo` | 2 | keep | widget with temperatures and load, never on the phone |
| `claude/release-audit` | 7 | keep until `BUILD.md` is done | clean build from an empty PC, `kernel.config` |
| `claude/native-build` | 20 | take over two notes, then tag | cooling, running without batteries |
| `claude/iris-build` | 42 | tag | one-time scripts of the decoder's first day |
| `claude/dp-1366` | 7 | tag, one line in `LESSONS` | slanted picture at 1366x768, use 1360x768 |
| `claude/oneli-ov50a` | 1 | tag, one line in `LESSONS` | main camera study. A published stabiliser driver can erase its chip |
| `sol/oneli-wifi-kit` | 9 | tag | test kit for Wi-Fi, December 20 |
| `sol/oneli-wifi-analysis` | 2 | tag | Wi-Fi review, December 20 |
| `claude/oneli-rtc-patch` | 1 | tag | first form of the clock patch, main has the final one |
| `docs/oneli-hardware-status-2026-12-19` | 1 | tag | old status |
| `astra/oneli-acceleration-status-4af0719` | 3 | tag | old assignments |
| `astra/fingerprint-pid1-20261222` | 1 | tag | one workflow |
| `claude/rotation-button` | 1 | tag | one handoff, main's is newer |
| `claude/oneli-fingerprint` | 3 | delete | same files are in main |
| `claude/port-comparison` | 1 | delete | same file is in main |

## Issues

Only two are open. Nothing done yet.

- **#15:** close, the test ran on 16 December.
- **#36:** split and close. Fixed: preview upside down, black ultrawide, packages replaced by an upgrade. Open: the KWin crash.
- **New, one short issue each, as you proposed:** loudspeaker too quiet · KWin crashes · outer screen comes on with a monitor · `invalid ipcrouter packet` · camera colours and focus (after the run of 27 December).
- **One more from me:** the phone resets when docked while USB data is waiting. Seen 3 of 3 on 20 December, no repair installed.

## Next, after your answer

Docs first, then workflows, then tools, one pull request each. Both numbers are checked after every step: recipe `53497206aea9…`, camera `2e84a5ed…`. Today both are right.
