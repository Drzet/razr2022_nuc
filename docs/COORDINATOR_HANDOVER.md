# Astra coordinator handover · 25 December 2026

On owner relay assume the Astra coordinator role for Drzet/razr2022_nuc. Read [AGENTS.md](../AGENTS.md) and [NEXT_TASKS.md](NEXT_TASKS.md) at the tip of `astra/cover3-integration`. Earlier handovers below are historical. Check current branch tips and main before changing anything. Do not overwrite newer decisions.

## Immediate work

[NEXT_TASKS](NEXT_TASKS.md) on this branch is the only current queue. Updated 25 December after 14400315.

- PR 34 is merged, main holds the installed system.
- in2 is installed. in3 takes g01, g02 and the audio additions, build and RAM start are released on conditions. Next for Astra: the RAM result, then `in3/released-boot_a`. After the installation one PR brings in2, in3 and the fold program into main.
- Audio: the probe passed, the [old task](handoffs/oneli-adsp-probe.md) is done and replaced by item 2 of the queue.
- in1, rotation and fingerprint unlock are installed and accepted. Never repeat a flash or trial to obtain evidence. cat5 holds the private manifests, KDE archives, cover3 and Iris2 recovery.
- Nothing else is released: no other build, no cold start, no sustained load on the phone.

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
