# Open work · 27 December 2026

Agents are named by their ID, see [AGENTS](../AGENTS.md). The owner relays, merges, deletes branches and tests on the phone. Nothing here releases a build or a flash by itself.

**Goal (owner, 26 December): first repair everything on `margay3` that can be repaired. A bit later perhaps cellular and eSIM. The rest waits.** No release work.

1. **Repair, one after the other:** cameras · outer screen with a monitor (#42) · KWin (#41) · reset when docking (#44) · DisplayPort sound from the desktop · volume keys, vibration, flash. What needs a kernel is collected for one build.
2. **Then perhaps:** cellular and eSIM.
3. **Waits,** with a line in [STATUS](STATUS.md): suspend · inner camera · GPS, NFC · speaker protection · `ipcrouter` message (#43).

## Now

**First on the phone: the flip battery** (owner, 29 December, [#58](https://github.com/Drzet/razr2022_nuc/issues/58)). Everything else waits for the phone, offline work may go on.

1. One run of [`core-watchdog try`](../tools/native-shell/optional/core-watchdog/README.md) on margay3: **passed, 29 December.** The phone restarts by itself.
2. `margay4` (`70f17625`): **installed and checked, 29 December.** Way back: `install-margay4 back`.
3. First charge, first use: **passed, 29 and 30 December**, with [margay4-flip](../tools/native-shell/optional/margay4-flip/README.md) and [margay4-flip3](../tools/native-shell/optional/margay4-flip3/README.md). Both packs powered the phone for over three minutes, the charge reached 480 mA. It ended early at a wrong limit for the main pack, not at a fault. Phone back on `margay4`, all starts spent.
4. `flip` · [PR #104](https://github.com/Drzet/razr2022_nuc/pull/104) addresses the [independent review](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8229824085). [Paired kernel](../tools/native-shell/optional/margay4-paired/README.md) read by `coordinator`, recipe `f18811241ad5`. Released for the build and for starts from RAM until its check has passed. Not released: the installation.

### The other work

1. **Cameras · `camera`.** +oneli7 installed. [Issue 57](https://github.com/Drzet/razr2022_nuc/issues/57) passed all five PipeWire captures. The owner confirmed both previews. **Suspended (owner, 28 December).** Autofocus is prepared for margay3 (PR 65). `kernel` has handed the phone back on 28 December, #41 and #42 are only watched. Keep +oneli6 for rollback. [Handoff](CAMERA.md).
2. **Outer screen comes on with a monitor** ([#42](https://github.com/Drzet/razr2022_nuc/issues/42)) **· `kernel`.** Repair installed 27 December, right with a monitor on the dock. KDE's layout was right by itself then, so the program had nothing to correct. Just watch.
3. **KWin crashes** ([#41](https://github.com/Drzet/razr2022_nuc/issues/41)) **· `kernel`.** Cause found: waking the screen by two taps writes into freed memory, a known fault of KWin. KDE's repair for our version ([`tools/kwin`](../tools/kwin/kwin-tap)) is installed and running since 28 December. Just watch: the crashes were rare.
4. **`margay4`** ([#71](https://github.com/Drzet/razr2022_nuc/issues/71)) **· `kernel`.** Installed on 29 December: volume up, torch button, restart of a dead kernel after 5 s. [STATUS](STATUS.md) and [HARDWARE](HARDWARE.md) have to follow.

5. **Cellular, first question only: can Linux read the eSIM? · `cellular`.** Scripts accepted, PR #92: [`run-cellular`](../tools/native-shell/optional/cellular/run-cellular), rules and commands in the [record](evidence/cellular-esim-2026-12-29.md). Three starts on 30 December, all spent. In the third **the modem ran for 10 minutes**, patch `0004` works. No eSIM answered, but the radio was off and Linux never switched the NFC chip on: undecided (`coordinator`).
   **Found in the log: the modem was blocked.** It asked for Motorola's calibration files, got none and wrote `dhob functionality blocked`. They are in `persist`, the script now gives it copies.
   **Next test, script only, same image:** that, a SIM card in the tray as the control, radio off. Card seen and eSIM not: radio on for at most 60 s. Read by `coordinator`, released for one start. The owner allows the radio in these tests (30 December, 19:05), no need to ask again. **SIM card seen, modem not blocked and still no eSIM: cellular ends there.** Answer: data path next, as its own plan. No activation code before that.
6. **cat5 does not see the phone after the wall charger** ([#101](https://github.com/Drzet/razr2022_nuc/issues/101)) **· `kernel`.** Gap found in the connector driver and closed in the emulator, whether the phone falls into it is open. Next time it happens: [`usb-state`](../tools/native-shell/optional/usb-return/README.md), only reads. The patch goes into the next kernel after a B.

## Waiting

| What | Waits for |
|---|---|
| `try-sound dp`: sound over DisplayPort from the desktop, and while unplugging | an evening at a monitor with speakers |
| Phone resets when docked with USB data waiting ([#44](https://github.com/Drzet/razr2022_nuc/issues/44)) | a decision about the patches on `claude/dock-reliability` |
| Memory speed on demand: M1 for the processor, M2 for graphics | heat, there is no limit by case temperature. **Both must be in before `crypto@1dfa000` gets a driver or is switched off**, see the trap in [LESSONS](LESSONS.md) |
| M4, cache-coherent Wi-Fi and USB | its own test with large transfers. A wrong entry damages data without a message |
| Other patches of the sister ports | [table](evidence/sister-ports-comparison-2026-12-26.md), verdicts "need" and "unclear" |
| Last old tools | **The next kernel, built from a commit** ([branch](https://github.com/Drzet/linux/tree/oneli/margay3), pushed 27 December, tree checked). Then `in2`, `in3`, `margay1`, `margay2` and the patch folders below them go. First move what is still used: `in3/common.sh`, `margay1/login-quiet`, `margay2/checks`, `margay2/late-start` |
| Twenty old branches `razr/oneli-…` in Drzet/linux | the owner. Only `razr/oneli-direct-qemu` and `razr/oneli-fdt-adapter-virt` hold code that `oneli/margay3` lacks, both for tests in QEMU |
| **Licence of this repository** | the owner's choice. There is none today |

## Just watch, no test sessions

Wi-Fi after days of use, clock after a power-off, inner touch losing its bus, first picture after a start, SLPI crashes, `SWR bus clsh detected` in the kernel log, `invalid ipcrouter packet` ([#43](https://github.com/Drzet/razr2022_nuc/issues/43)). Save the log only when something goes wrong.

## Ideas for later

Speaker protection (first step: the loudspeaker's data in the stock files) · autofocus · 10 bit video · four DisplayPort lanes · 90 to 144 Hz on the inner screen · limit by case temperature (`oneli-skin-limit` is a proposal) · [the NUC](NUC.md)
