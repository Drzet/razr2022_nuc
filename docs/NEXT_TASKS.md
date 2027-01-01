# Open work · 1 January 2027

"Now" and "The other work" were compared with the issues on 1 January. "Waiting" and the ideas are older and were not checked again.

Agents are named by their ID, see [AGENTS](../AGENTS.md). The owner relays, merges, deletes branches and tests on the phone. Nothing here releases a build or a flash by itself.

**Goal (owner, 31 December): a working system, without tests that are not needed.** No public release until he asks.

1. **Repair:** USB-A charger (#142) · fingerprint (#105) · reset when docking (#44) · cameras · DisplayPort sound from the desktop · vibration, flash. What needs a kernel is collected for one build.
2. **Waits,** with a line in [STATUS](STATUS.md): suspend · inner camera · GPS, NFC · speaker protection · `ipcrouter` message (#43).

## Now

**`margay5` is on the phone** (recipe `46eccaf7ed0e`, [STATUS](STATUS.md)). Installed by hand at the owner's request, in daily use, trial not completed. The phone is free.

- Optional, `coordinator`: `./run finish` in [`margay5`](../tools/native-shell/optional/margay5/README.md) after a normal restart. It only reads the installed kernel and needs cat5. Memory is on now, so first `echo on > ~/oneli/private/margay5/memory` on cat5.
- Way back: `./run back` there, to `margay4-paired`. Needs cat5. Ask the owner first whether cat5 is at hand.

1. **Flip battery · `flip`** ([#58](https://github.com/Drzet/razr2022_nuc/issues/58)). Charging works on `margay5`. The repair so that a full pack is not charged again every 19 s is done and in `oneli/margay6`. **Left: one percentage for both packs in the panel.**
2. **Standby · `power`** ([#136](https://github.com/Drzet/razr2022_nuc/issues/136)), with `power-collapse` (#137), `power-suspend` (#139) and `on-phone` (#138). The audits and the reading tool are merged into `power/margay5` (PRs 140, 141), not main. **The quiet capture is done** ([#138](https://github.com/Drzet/razr2022_nuc/issues/138#issuecomment-8261765196)): about 85 mA, no deep state of the chip in 4 h, USB awake without a cable, about 200 timer interrupts a second. The USB trial of the same evening: USB goes to sleep without a cable and comes back, but the run stopped before the draw was measured, at the line `HS-PHY not in L2`. **No repeat is asked of the owner.** USB stays on for now. The Wi-Fi timer that may keep the chip awake is not changed, that could stall Wi-Fi. **Pauses until a next kernel is planned,** the parts for it are below. `suspend-session` is not released, no suspend.
3. **USB-A charger is taken for a computer port, 100 mA · `kernel`** ([#142](https://github.com/Drzet/razr2022_nuc/issues/142)). A real fault in the connector driver is found and [repaired as a patch](../tools/native-shell/optional/usb-a-charger/README.md), whether it is the cause is not shown. Until then USB-C to C.

### The other work

1. **Cameras · `camera`.** +oneli7 installed. [Issue 57](https://github.com/Drzet/razr2022_nuc/issues/57) passed all five PipeWire captures. The owner confirmed both previews. **Suspended (owner, 28 December).** Autofocus is prepared for margay3 (PR 65), to be fitted to `margay5`. Keep +oneli6 for rollback. [Handoff](CAMERA.md).
2. **Fingerprint** ([#105](https://github.com/Drzet/razr2022_nuc/issues/105)) **· `kernel`.** No failed loading since 30 December. The lock screen stops taking the finger after an hour: the limit is in our sensor driver, [found and repaired as a patch](../tools/fingerprint/optional/identify-no-timeout/README.md). Listening costs no battery that can be seen. **Approved as a normal update without a new kernel,** `kernel` prepares it. After it: finger and password at the same time in `sudo` and admin windows, without a time limit ([#175](https://github.com/Drzet/razr2022_nuc/issues/175), wish of the owner) **· `upstream`** since 1 January, offline. Installed only after the update of `kernel`. [Private feasibility lab](../tools/fingerprint/optional/parallel-lab/README.md): 18 isolated process/PTY tests pass; packaged PAM positive and private D-Bus tests are blocked in the cloud. The trusted sudo/KDE frontend integration, real tests, install and rollback are still open. No activation.
3. **Automatic brightness of the inner screen · `camera`** ([#70](https://github.com/Drzet/razr2022_nuc/issues/70), owner, 1 January). The sensor behind the inner screen is read, and the light it gets from the screen itself is measured. [Desktop trial and removal](../tools/sensors/brightness/README.md) updated after repeated Konsole to Vivaldi switches progressively dimmed the phone. Check the correction in normal use. Autofocus stays paused.
4. **The next kernel, `margay6` · `kernel`** ([#189](https://github.com/Drzet/razr2022_nuc/issues/189)). Built from the commit `d5df204919b0` of `oneli/margay6` in Drzet/linux, recipe in [`margay6`](../tools/native-shell/optional/margay6). No build before the review and the owner's yes. `upstream` reads the recipe first, then `coordinator`.
   - **In the commit already, nothing to do:** everything of `margay5`, the full pack repair (#173), the temperature reading that waits 501 ms (#197), no fixed Bluetooth address (#184), no `oneli-dp` messages (#185). The [Bluetooth service](../tools/native-shell/optional/bt-address/README.md) it needs is on the phone.
   - **To be added by `kernel`, on top:** the [network settings](../tools/native-shell/optional/network-options/README.md) of #151, for NordVPN's firewall, Docker, `ufw`, IPsec, shares and USB modems, checked against the running configuration · the two log patches of [#142](../tools/native-shell/optional/usb-a-charger/observe.md), `0002` and `0003` · [`0001`](https://github.com/Drzet/razr2022_nuc/blob/power/margay5/tools/native-shell/optional/usb-runtime-l2/README.md) for the message `HS-PHY not in L2` (#156), from the branch `power/margay5`.
   - **Not in this kernel:** the connector repair `0001` of #142 and the one of #101, they wait for what the logs show, cat5 and the dock must keep their USB.
   - **For standby, also to be added:** the [measuring point](https://github.com/Drzet/razr2022_nuc/blob/power/margay5/tools/native-shell/optional/power-collapse/idle-events/README.md) of #159 (`0001-decision.patch` and `event.config`, from `power/margay5`). It shows what keeps the chip from deep sleep, off until it is switched on. `margay6` itself is not expected to draw less: it makes the cause visible, the repair comes after it. Its command for the owner is `power-collapse`'s, by the conditions in [#136](https://github.com/Drzet/razr2022_nuc/issues/136).
   - Its recipe: without the long unattended trial, the 30 minute drain and the 10 MB downloads.
5. **cat5 does not see the phone after the wall charger** ([#101](https://github.com/Drzet/razr2022_nuc/issues/101)) **· `kernel`.** Gap found in the connector driver and closed in the emulator, whether the phone falls into it is open. Next time it happens: [`usb-state`](../tools/native-shell/optional/usb-return/README.md), only reads. The patch is not in `margay6`, it goes into a later kernel after a B.
6. **Into the normal Linux kernel · `upstream`** ([#177](https://github.com/Drzet/razr2022_nuc/issues/177)). Offline, next to the other work. Nothing is sent to the kernel lists or started on the phone without the owner's own yes.
   - **Loader:** [phone loader source](../tools/native-shell/optional/upstream-phone-loader/README.md) merged in #192, unselected. The coordinator reproduced all 27 emulator cases. It rests; actual entry, backing, longer-image placement and phone reset conduit require separate owner-approved trial. No build or trial is being prepared.
   - **Device tree:** [mail-format RFC](../tools/native-shell/optional/upstream-submission/dt/README.md) for coordinator review. Both DTBs compile, but the existing TLMM binding still warns on the fallback. Ask maintainers only after owner approves posting.
   - **ADC7 timeout:** [separate IIO review draft](../tools/native-shell/optional/upstream-submission/adc/README.md). Revised for the documented 501 ms deadline and EOC check from public Qualcomm prior art. Target object and host fault-injection tests pass; no handset test.
   - **DSC parity:** [separate DRM/MSM review draft](../tools/native-shell/optional/upstream-dsc-parity/README.md), source-level allocator tests and target object pass. No isolated hardware test; human review before sending. DP replug waits for dock reset #44.
   - **Outer screen with a monitor (CTL clean-up):** [Xi Zhang's series](../tools/native-shell/optional/upstream-ctl-review/README.md) of October repairs the same fault and more, and waits on the list without a review by the maintainers. No patch of ours. To try it on oneli in place of ours and report the result there: after `margay6`, the owner decides. [Offline apply check](../tools/native-shell/optional/upstream-ctl-review/xi-margay5-apply.md): exact 2,3,4,6 apply after removing our adaptation; no build.
   - **Our 134 patches, [sorted](evidence/upstream-patch-triage-2027-01-01.md):** 11 nearly ready to send, 82 to be rewritten, 22 already in Linux or on a list, 19 only for this phone. What others wrote is theirs to send.
7. **Clean-up · `housekeeping`** ([#179](https://github.com/Drzet/razr2022_nuc/issues/179), owner, 1 January). Every phone gets its own Bluetooth address, needed before a public release. Unused debug messages go: [patch for `oneli-dp`](../tools/native-shell/optional/dp-messages/0001-drm-msm-remove-oneli-dp-debug-messages.patch), unselected. Those for USB-C stay until #101 and #142 are closed.
8. **A short patch series · `housekeeping`** ([#189](https://github.com/Drzet/razr2022_nuc/issues/189), owner, 1 January). [`oneli/margay5`](../tools/native-shell/optional/clean-branch/README.md) is on GitHub, the same source as `margay5`. `oneli/margay6` holds the four repairs (#173, #184, #185, #197) as well and is on GitHub. Recipe `margay6` names it. Done.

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

KWin crashes ([#41](https://github.com/Drzet/razr2022_nuc/issues/41), repaired 28 December), outer screen with a monitor ([#42](https://github.com/Drzet/razr2022_nuc/issues/42), repaired 27 December), Wi-Fi after days of use, clock after a power-off, inner touch losing its bus, first picture after a start, SLPI crashes, `SWR bus clsh detected` in the kernel log, `invalid ipcrouter packet` ([#43](https://github.com/Drzet/razr2022_nuc/issues/43)). Save the log only when something goes wrong.

## Ideas for later

Speaker protection (first step: the loudspeaker's data in the stock files) · autofocus · 10 bit video · four DisplayPort lanes · 90 to 144 Hz on the inner screen · limit by case temperature (`oneli-skin-limit` is a proposal) · [the NUC](NUC.md)
