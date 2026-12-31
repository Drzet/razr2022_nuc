# Open work · 27 December 2026

Agents are named by their ID, see [AGENTS](../AGENTS.md). The owner relays, merges, deletes branches and tests on the phone. Nothing here releases a build or a flash by itself.

**Goal (owner, 26 December): first repair everything on `margay3` that can be repaired. A bit later perhaps cellular and eSIM. The rest waits.** No release work.

1. **Repair, one after the other:** cameras · outer screen with a monitor (#42) · KWin (#41) · reset when docking (#44) · DisplayPort sound from the desktop · volume keys, vibration, flash. What needs a kernel is collected for one build.
2. **Then perhaps:** cellular and eSIM.
3. **Waits,** with a line in [STATUS](STATUS.md): suspend · inner camera · GPS, NFC · speaker protection · `ipcrouter` message (#43).

## Now

**First on the phone: the flip battery** (owner, 29 December, [#58](https://github.com/Drzet/razr2022_nuc/issues/58)). Installed on 30 December, the phone is free.

1. One run of [`core-watchdog try`](../tools/native-shell/optional/core-watchdog/README.md) on margay3: **passed, 29 December.** The phone restarts by itself.
2. `margay4` (`70f17625`): **installed and checked, 29 December.** Way back: `install-margay4 back`.
3. First charge, first use: **passed, 29 and 30 December**, with [margay4-flip](../tools/native-shell/optional/margay4-flip/README.md) and [margay4-flip3](../tools/native-shell/optional/margay4-flip3/README.md). Both packs powered the phone for over three minutes, the charge reached 480 mA. It ended early at a wrong limit for the main pack, not at a fault. Phone back on `margay4`, all starts spent.
4. `flip` · **[`margay4-paired`](../tools/native-shell/optional/margay4-paired/README.md) is installed since 30 December, 20:45.** Recipe `f18811241ad5`, image `cb736ae920b3`. The flip pack charges and is used by itself. Way back: `./run back` to `margay4`. **Open:** idle drain was 256 mA with the pack and 198 mA without, three minutes each, not a fair comparison. Measure over hours. With the next recipe: the search for `Oops:` in `run` also matches `ramoops:`, a false stop.
   - #58 · Gauges accepted. [Daily charging fix](../tools/native-shell/optional/margay5/0016-daily.patch) and reader ready for review. `cellular` integrates both into margay5. Check both full capacities before combining.

### The other work

1. **Cameras · `camera`.** +oneli7 installed. [Issue 57](https://github.com/Drzet/razr2022_nuc/issues/57) passed all five PipeWire captures. The owner confirmed both previews. **Suspended (owner, 28 December).** Autofocus is prepared for margay3 (PR 65). `kernel` has handed the phone back on 28 December, #41 and #42 are only watched. Keep +oneli6 for rollback. [Handoff](CAMERA.md).
2. **Outer screen comes on with a monitor** ([#42](https://github.com/Drzet/razr2022_nuc/issues/42)) **· `kernel`.** Repair installed 27 December, right with a monitor on the dock. KDE's layout was right by itself then, so the program had nothing to correct. Just watch.
3. **KWin crashes** ([#41](https://github.com/Drzet/razr2022_nuc/issues/41)) **· `kernel`.** Cause found: waking the screen by two taps writes into freed memory, a known fault of KWin. KDE's repair for our version ([`tools/kwin`](../tools/kwin/kwin-tap)) is installed and running since 28 December. Just watch: the crashes were rare.
4. **`margay4`** ([#71](https://github.com/Drzet/razr2022_nuc/issues/71)) **· `kernel`.** Installed on 29 December: volume up, torch button, restart of a dead kernel after 5 s. [STATUS](STATUS.md) and [HARDWARE](HARDWARE.md) have to follow.

5. **Mobile data works from Linux · `cellular`.** 30 December, 22:53, recipe `8e467bf895db`, started from RAM: profile loaded onto the eSIM, network found (roaming), **10 MB over 4G at 39 Mbit/s, over 5G at 59 Mbit/s**, IPv4 only. No crash, partitions unchanged, batteries at most 34 °C. Text messages not tried, the plan has data only. All starts spent.
   - **Loading a profile needs `LPAC_CUSTOM_ES10X_MSS=255`.** With lpac's 120 bytes the chip refused every package at the first step (`initialiseSecureChannel`, `invalidSignature`), and lpac only said `unknown,unknown`. Seen three times, gone with 255. The script sets it now.
   - The eSIM answers with the radio off when the NFC chip has power before the modem starts.
   - Recorded, and the script sets the 255. **Next: [`margay5`](../tools/native-shell/optional/margay5/README.md)**, recipe `ee8da55441f7`, waits for `coordinator`: review and `released-build`. Then the build, one start from RAM, the installation ([plan](evidence/cellular-permanent-plan-2026-12-30.md)). A window for the eSIM comes later.
6. **Battery drain, two big ones** (owner, 30 December, measured in [#76](https://github.com/Drzet/razr2022_nuc/issues/76)). The phone lasts about 5 h with the screen off.
   - **Wi-Fi without power saving: 320 mA becomes 196 mA with it.** No kernel needed. `oneli-local`: a small service, saving on when no screen is in use, off when one is, set again after every join, a switch to turn it off. Look out for a monitor with both phone screens dark, and for the losses of 26 December.
   - **Memory at 3196 MHz all the time.** Cost not measured. Needs a kernel after `margay5` · `kernel`, offline now: M1 for the processor and M2 for graphics together, then release the start requests. Never one without the other, see the trap in [LESSONS](LESSONS.md). `margay5` must show with `read-votes` that the start requests are still there, IPA adds a new one. **[Plan](evidence/memory-speed-plan-2026-12-30.md)**, first step is a [measurement](../tools/native-shell/optional/memory-speed/README.md) without a build, written, waits for `coordinator`.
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
