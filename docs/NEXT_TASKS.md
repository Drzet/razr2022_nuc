# Open work · 1 January 2027

"Now" and "The other work" were compared with the issues on 1 January. "Waiting" and the ideas are older and were not checked again.

Agents are named by their ID, see [AGENTS](../AGENTS.md). The owner relays, merges, deletes branches and tests on the phone. Nothing here releases a build or a flash by itself.

**Goal (owner, 31 December): a working system, without tests that are not needed.** No public release until he asks.

1. **Repair:** chargers and computers on USB-A cables (#142, #101) · fingerprint (#105) · reset when docking (#44) · cameras · DisplayPort sound from the desktop · vibration, flash. What needs a kernel is collected for one build.
2. **Waits,** with a line in [STATUS](STATUS.md): suspend · inner camera · GPS, NFC · speaker protection · `ipcrouter` message (#43).

## Now

**`margay6` is on the phone** (recipe `1aa09287ba6a`, [STATUS](STATUS.md)), installed on 1 January after a start from RAM. In normal use. The phone is free.

- Way back: `./run back` in [`margay6`](../tools/native-shell/optional/margay6/README.md), to `margay5`. Needs cat5. Ask the owner first whether cat5 is at hand.
- To see with it, in normal use: the service that loads the charging driver after a restart, NordVPN's firewall (#151), the full flip pack (#58), later the standby measurement (#136).

1. **Flip battery · `flip`** ([#58](https://github.com/Drzet/razr2022_nuc/issues/58)). Charging works on `margay5`. The repair so that a full pack is not charged again every 19 s is in `margay6`. **Left: one percentage for both packs in the panel.**
2. **Standby · `power`** ([#136](https://github.com/Drzet/razr2022_nuc/issues/136)), with `power-collapse` (#137), `power-suspend` (#139) and `on-phone` (#138). The audits and the reading tool are merged into `power/margay5` (PRs 140, 141), not main. **The quiet capture is done** ([#138](https://github.com/Drzet/razr2022_nuc/issues/138#issuecomment-8261765196)): about 85 mA, no deep state of the chip in 4 h, USB awake without a cable, about 200 timer interrupts a second. The USB trial of the same evening: USB goes to sleep without a cable and comes back, but the run stopped before the draw was measured, at the line `HS-PHY not in L2`. **No repeat is asked of the owner.** USB stays on for now. The Wi-Fi timer that may keep the chip awake is not changed, that could stall Wi-Fi. **Next: the measurement that shows what keeps the chip awake,** on `margay6`, when `power-collapse` has repaired the last three points ([#205](https://github.com/Drzet/razr2022_nuc/pull/205)). `suspend-session` is not released, no suspend.
   - **Light sleep for daily use · `power-suspend`** ([#139](https://github.com/Drzet/razr2022_nuc/issues/139), owner, 2 January). [Answers and plan](evidence/light-sleep-daily.md), [runner for `margay6`](../tools/native-shell/optional/power-suspend/README.md). **Waits for the coordinator's review and the owner's yes to the first sleep.**
3. **Charging as in Android · `coordinator`** ([#217](https://github.com/Drzet/razr2022_nuc/issues/217)). In use since 1 January: [driver](../tools/native-shell/optional/upstream-main-charger/README.md), [heat steps](../tools/native-shell/optional/charge-heat/README.md), [every message of Android beside ours](../tools/native-shell/optional/upstream-main-charger/ANDROID.md), checked by Astra. Way back: `charge-heat back`. Open: why one power bank with PD stays at 5 V.
4. **Watchdog as in Android** ([#226](https://github.com/Drzet/razr2022_nuc/issues/226)). Shown on 1 January (#228): the hypervisor restarts the phone out of a complete freeze. One watchdog for the whole phone with Android's times, the flip driver a part of it, [is merged as a patch](../tools/native-shell/optional/upstream-shared-gunyah-watchdog/README.md) (#235) and selected for the next kernel. The spare core stays in `margay6` until then.

### The other work

1. **Cameras · `camera`.** +oneli7 installed. [Issue 57](https://github.com/Drzet/razr2022_nuc/issues/57) passed all five PipeWire captures. The owner confirmed both previews. **Suspended (owner, 28 December).** Autofocus is prepared for margay3 (PR 65), to be fitted to `margay5`. Keep +oneli6 for rollback. [Handoff](CAMERA.md).
2. **Fingerprint** ([#105](https://github.com/Drzet/razr2022_nuc/issues/105)) **· `kernel`.** No failed loading since 30 December. The lock screen stops taking the finger after an hour: the limit is in our sensor driver. Listening costs no battery that can be seen. [The update of the library and the way back](../tools/fingerprint/optional/identify-no-timeout/README.md) are reviewed, **installed on 1 January**. Left: a lock longer than an hour, in normal use. `sudo` and admin windows wait three minutes for the finger, then ask for the password (#211, in place of [#175](https://github.com/Drzet/razr2022_nuc/issues/175)).
3. **Automatic brightness of the inner screen · `camera`** ([#70](https://github.com/Drzet/razr2022_nuc/issues/70), owner, 1 January). The sensor behind the inner screen is read, and the light it gets from the screen itself is measured. [Desktop trial and removal](../tools/sensors/brightness/README.md) updated after repeated Konsole to Vivaldi switches progressively dimmed the phone. Check the correction in normal use. Autofocus stays paused.
4. **The kernel after `margay6`:** nothing is released. It waits for the USB patch (#142). Collected:
   - Data wires free while the charger firmware looks at them (#142, #101).
   - Current of a computer port from the USB driver itself, and the heat limit, both in `qcom_battmgr`. Then the separate driver has less to do.
   - Linux asks each charger for its offers (`GET_PDOS`), as Android does (#217). The debug window of `ucsi` asks for 24 bytes, this firmware allows 16.
   - A wake-up every 70 s while charging and asleep, as Android has it.
   - Flip pack: surface heat steps, 3 minutes of wait on a weak charger, fewer log lines (#58). Patch: [#239](https://github.com/Drzet/razr2022_nuc/pull/239), **in place of** the one of #235, which it contains. `charge-heat` tells it the step, so its new version comes along.
   - **The watchdog of #235,** `CONFIG_ONELI_GUNYAH_WATCHDOG=y`.
   - **The charging driver has to come along.** It loads on `7.3.0-rc6-margay6` only. Under another kernel the phone would charge without the heat steps, without Android's messages and with 100 mA on a computer. Either into the kernel or built again with it, and the service with it. Part of the recipe, checked at the start from RAM.
   - Connector repair `0001` of #142 and the one of #101: both treat a consequence, decide again.
5. **Chargers and computers on USB-A cables are mixed up · `kernel`** ([#142](https://github.com/Drzet/razr2022_nuc/issues/142), [#101](https://github.com/Drzet/razr2022_nuc/issues/101)). The charger firmware sees the state of our USB hardware and not the partner: asleep always "computer", awake after a sleep always "charger" ([table and task](https://github.com/Drzet/razr2022_nuc/issues/142#issuecomment-8290810167)). Until it is repaired, by hand: `power/control` of `a600000.usb` on `auto` for cat5, on `on` for chargers.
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
