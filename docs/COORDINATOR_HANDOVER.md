# Astra coordinator handover · 25 December 2026

On owner relay assume the Astra coordinator role for Drzet/razr2022_nuc. Read [AGENTS.md](../AGENTS.md) and [NEXT_TASKS.md](NEXT_TASKS.md) at this handover commit on `astra/cover3-integration`. Queue decision [00812ce7](https://github.com/Drzet/razr2022_nuc/blob/00812ce7874a96bf3d40e4634c2179da230136f5/docs/NEXT_TASKS.md) governs until superseded. Earlier handovers below are historical. Check current branch tips and main before changing anything. Do not overwrite newer decisions.

## Immediate work

- Await the owner-relayed rotation button delivery. Item 5 grants a conditional single update once its criteria are met. No need to request another release for unchanged scope. [Sensors 455a53eb](https://github.com/Drzet/razr2022_nuc/blob/455a53eb915223a6484cfd8c206bb122607e551a/docs/handoffs/oneli-sensors.md) on claude/sensors-trial-fix includes rotation-button c20fe4e7. Three earlier failure cases independently passed offline. The widget is draft, the full installer omits it, and I could not compile the C service locally because GLib headers were missing. Require final build and private-bus evidence per item 5. Keep the existing DSP supervisor untouched.
- Owner confirmed working automatic rotation from 5536d7d7 after one restart. No subsequent sensor deployment reported. Earlier SLPI crash unexplained. Original KDE and D-Bus state uncertain. Rotation needs separate recovery if returning to cover3. Do not disturb ultrawide for GPIO115.
- [Frozen in1](https://github.com/Drzet/razr2022_nuc/blob/6cf008ad2dfd10e86bfa64296f5de630032a59d3/docs/handoffs/oneli-inner-touch.md) released for one owner installation. Rotation setup reported in1 running. Separate boot_a readback and final desktop-install result remain unconfirmed here. Check newer handoffs or existing logs before closing item 3. Never repeat the flash to obtain evidence. Preserve cat5 private manifests, KDE archives, cover3 and Iris2 recovery. Both rear cameras included. Inner camera parked. Track intermittent touch timeout, panel retry, backlight failures and Plasma crash. Folded use unsupported.
- Keep sustained builds on hold pending battery review. Fingerprint functional evidence accepted only. No authentication deployment. No deliberate cold starts, repeated qualification, speculative rebuilds or handset operations by coordinator.

## Coordination practice

Owner relays tasks and results, operates hardware, merges PRs and controls branch deletion. Review pinned source and evidence, distinguish owner reports from independent checks, update the active queue on the integration branch with a scoped docs commit and verify readback. Return the exact commit link and short relay text. No direct main pushes. Keep commands single-line and mark inferences [INFERRED].

---

# Coordinator handover · 23 December 2026

Start with [23 December decisions and all 35 branch tips](INTEGRATION-2026-12-23.md). Main 58493955 includes #27. The installed desktop reported by the owner is Iris2 2ccb7fe8. Use its matching modules for rollback. Thermal owns the next integrated recipe on relay. P monitoring and T validation precede sustained load. The following 22 December handover preserves earlier recovery checks and assignment history.

Astra owns integration, decisions and acceptance. The owner relays work, operates hardware, merges main, deletes branches and controls releases. Claude reviewed 3b351ed1. See the [review disposition](RECONCILIATION.md#retention-checklist). Start at [AGENTS](../AGENTS.md), [queue](NEXT_TASKS.md), [chronology](STATUS.md), [hardware register](HARDWARE_STATUS.md) and [ledger](RECONCILIATION.md). The [previous handover](https://github.com/Drzet/razr2022_nuc/blob/3c65e0f8fb5c303c55a6620f29454fe39a1ee3eb/docs/COORDINATOR_HANDOVER.md) preserves earlier pins.

## Resume without chat history

- Record the owner-relayed coordination SHA, main and live work heads. Main at review was ffad8f70ee368bf021071ad377225b9bd6dd4c69. Cold preparation was 3c65e0f8fb5c303c55a6620f29454fe39a1ee3eb. The 400-module e929714 control image 54bee73a was matched and 69a1eefa changed init only. Preserve the tested guard on Drzet/linux 6ae444199945 plus the recorded patches. Preserve private images and digests with matching modules. Do not assume fallback B works. Before any trial verify an accessible known-good image and matching modules with hashes on cat5. Lynx reportedly holds the only stock and partition backups. Defer destructive recovery until verified copies are accessible.
- Debian uses A and userdata. Preserve Profile B, the wired fallback, boot order, slot margin, stock layout and private backups. The [native record](native-status.md#recovery) contains rescue history. [December 13](RECOVERY.md) concerns an earlier boot stage. Do not use an Android wipe, GPT restoration or a new flash as routine diagnosis.
- Read [cold evidence and controls](handoffs/oneli-cold-start-prep-2026-12-22.md) first. Claude reported 21/21 offline tests. Astra reran 19 successfully, with real journal export and modprobe lookup skipped locally. BusyBox internal rm could not be replaced for the false-success fixture. No handset validation of those controls. A partial log is inconclusive. Keep exports private.
- Separate failed cold attempts, automatic retries, charging-mode transitions, warm reboots and PC-to-dock resets. Match source timestamps by boot ID. RPMh state_synced reports queueing, not electrical state. [INFERRED] Radio sequencing, clock synchronization and a watchdog remain alternative hypotheses. Neither Bluetooth nor PDR is established as the cold trigger.
- The [guard trial](notes/init-handoff-race-2026-12-22.md) passed six starts with unrecorded Wi-Fi state. No further scheduled reboots. Follow [current assignments](NEXT_TASKS.md) and keep camera and fingerprint optional.
- Camera work continues. Fingerprint offline checks passed, its agent is assigned P on relay. Assign [other packages](ASSIGNMENTS.md) by explicit relay after review. Record the resulting handoff and accepted scope in this tree. Do not infer readiness from compilation alone.

## Independent review brief · completed for 3b351ed1

Compare the integration head with main and 3c65e0f. Confirm the default patch list, no-internal-audio trim, pause switch default, Profile B service differences, release access exclusions, firmware search path, cat5 build, optional Iris and 0036 isolation. Check that no active camera or fingerprint work is overwritten. Review recovery assumptions, private artifact availability and undocumented lab findings. Identify any mismatch between source and the last known installed recipe. Return one discrepancy list with commit references, missing hardware facts and a merge recommendation. No new build for unchanged inputs, no device operations or branch deletion.
