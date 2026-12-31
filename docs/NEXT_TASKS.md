# Open work · 31 December 2026

Agents are named by their ID, see [AGENTS](../AGENTS.md). The owner relays, merges, deletes branches and tests on the phone. Nothing here releases a build or a flash by itself.

**Goal (owner, 31 December): a working system, without tests that are not needed.** No public release until he asks.

1. **Repair:** USB-A charger (#142) · reset when docking (#44) · cameras · DisplayPort sound from the desktop · vibration, flash. What needs a kernel is collected for one build.
2. **Waits,** with a line in [STATUS](STATUS.md): suspend · inner camera · GPS, NFC · speaker protection · `ipcrouter` message (#43).

## Now

**`margay5` is on the phone** (recipe `46eccaf7ed0e`, [STATUS](STATUS.md)). Installed by hand at the owner's request, in daily use, trial not completed. The phone is free.

- Optional, `coordinator`: `./run finish` in [`margay5`](../tools/native-shell/optional/margay5/README.md) after a normal restart. It only reads the installed kernel and needs cat5. Memory is on now, so first `echo on > ~/oneli/private/margay5/memory` on cat5.
- Way back: `./run back` there, to `margay4-paired`. Needs cat5. Ask the owner first whether cat5 is at hand.

1. **Flip battery · `flip`** ([#58](https://github.com/Drzet/razr2022_nuc/issues/58)). It reads 396 of 712 mAh, the main one 1697 of 2660. Are these the learned capacities? From existing logs, no new charge test. No combined percentage before the answer.
2. **Standby · `power`** ([#136](https://github.com/Drzet/razr2022_nuc/issues/136)), with `power-collapse` (#137), `power-suspend` (#139) and `on-phone` (#138). The audits and the reading tool are merged into `power/margay5` (PRs 140, 141), not main. **Next: one quiet capture of 4 h on battery,** two readings, approved by `coordinator`, led by `power`. It starts when the owner says yes. After it perhaps a comparison with USB asleep, with its own release. `suspend-session` is not released, no suspend.
3. **USB-A charger is taken for a computer port, 100 mA · `kernel`** ([#142](https://github.com/Drzet/razr2022_nuc/issues/142)). Offline first. Until then USB-C to C.

### The other work

1. **Cameras · `camera`.** +oneli7 installed. [Issue 57](https://github.com/Drzet/razr2022_nuc/issues/57) passed all five PipeWire captures. The owner confirmed both previews. **Suspended (owner, 28 December).** Autofocus is prepared for margay3 (PR 65). `kernel` has handed the phone back on 28 December, #41 and #42 are only watched. Keep +oneli6 for rollback. [Handoff](CAMERA.md).
2. **Outer screen comes on with a monitor** ([#42](https://github.com/Drzet/razr2022_nuc/issues/42)) **· `kernel`.** Repair installed 27 December, right with a monitor on the dock. KDE's layout was right by itself then, so the program had nothing to correct. Just watch.
3. **KWin crashes** ([#41](https://github.com/Drzet/razr2022_nuc/issues/41)) **· `kernel`.** Cause found: waking the screen by two taps writes into freed memory, a known fault of KWin. KDE's repair for our version ([`tools/kwin`](../tools/kwin/kwin-tap)) is installed and running since 28 December. Just watch: the crashes were rare.
4. **A window for the eSIM · `cellular`.** `lpa-gtk`, as its own pull request. It has to load profiles in pieces of 255 bytes, see [LESSONS](LESSONS.md).
5. **Wi-Fi saving · `housekeeping`** ([#76](https://github.com/Drzet/razr2022_nuc/issues/76)). Installed and running on the phone as user service `wifi-lock-powersave`, it follows the screen lock. It is not in the repository, so a new installation would lose it. Script and unit are in [#138](https://github.com/Drzet/razr2022_nuc/issues/138). Bring them in as one pull request, offline, then this line goes.
6. **The next recipe:** without the long unattended trial, the 30 minute drain and the 10 MB downloads.
7. **cat5 does not see the phone after the wall charger** ([#101](https://github.com/Drzet/razr2022_nuc/issues/101)) **· `kernel`.** Gap found in the connector driver and closed in the emulator, whether the phone falls into it is open. Next time it happens: [`usb-state`](../tools/native-shell/optional/usb-return/README.md), only reads. The patch goes into the next kernel after a B.

## Waiting

| What | Waits for |
|---|---|
| `try-sound dp`: sound over DisplayPort from the desktop, and while unplugging | an evening at a monitor with speakers |
| Phone resets when docked with USB data waiting ([#44](https://github.com/Drzet/razr2022_nuc/issues/44)) | a decision about the patches on `claude/dock-reliability` |
| M4, cache-coherent Wi-Fi and USB | its own test with large transfers. A wrong entry damages data without a message |
| Other patches of the sister ports | [table](evidence/sister-ports-comparison-2026-12-26.md), verdicts "need" and "unclear" |
| Last old tools | **The next kernel, built from a commit** ([branch](https://github.com/Drzet/linux/tree/oneli/margay3), pushed 27 December, tree checked). Then `in2`, `in3`, `margay1`, `margay2` and the patch folders below them go. First move what is still used: `in3/common.sh`, `margay1/login-quiet`, `margay2/checks`, `margay2/late-start` |
| Twenty old branches `razr/oneli-…` in Drzet/linux | the owner. Only `razr/oneli-direct-qemu` and `razr/oneli-fdt-adapter-virt` hold code that `oneli/margay3` lacks, both for tests in QEMU |
| **Licence of this repository** | the owner's choice. There is none today |

## Just watch, no test sessions

Wi-Fi after days of use, clock after a power-off, inner touch losing its bus, first picture after a start, SLPI crashes, `SWR bus clsh detected` in the kernel log, `invalid ipcrouter packet` ([#43](https://github.com/Drzet/razr2022_nuc/issues/43)). Save the log only when something goes wrong.

## Ideas for later

Speaker protection (first step: the loudspeaker's data in the stock files) · autofocus · 10 bit video · four DisplayPort lanes · 90 to 144 Hz on the inner screen · limit by case temperature (`oneli-skin-limit` is a proposal) · [the NUC](NUC.md)
