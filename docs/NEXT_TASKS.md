# Oneli queue · 22 December 2026

| Owner | Current scope | Exit condition |
|---|---|---|
| Owner → Astra | [Read-only collection](handoffs/oneli-cold-start-prep-2026-12-22.md#1-evidence) only. No reboot. | Review boot IDs, source times, controls, baseline, slot and a hashed recovery image with matching module tar on cat5 as specified in [STATUS](STATUS.md). |
| Astra | [Section 6](notes/reset-loop-review-2026-12-22.md#6-coordinator-follow-up--astra--22-december-2026) governs cold tests. Step 3 held pending the handoff review below. | Decide whether clock exclusion can distinguish a change from baseline. If neither driver binds normally, do not spend starts on a redundant exclusion. |
| Claude | Cold preparation accepted offline at 3c65e0f. [Independent review](RECONCILIATION.md#retention-checklist) received. | Preserve the separate init candidate and original control. |
| Camera and fingerprint agents | Continue existing assignments and pins. | Separate handoffs and shared-resource review before integration. |
| Other agents | [Prepared work packages](ASSIGNMENTS.md) await individual owner relay. Previous Sol assignments closed at recorded scope. | No duplicate builds or live tests. |

**New evidence after the review.** [Claude’s 14:59 collection and init candidate](https://github.com/Drzet/razr2022_nuc/blob/c70ff5b5aadd82f65fc21bf399e01335db5f76f1/docs/notes/init-handoff-race-2026-12-22.md) report three missing attempts after ramdisk handoff. The signal line occurs on the two subsequent surviving boots. The source permits a pre-exec child to inherit PID 1’s reboot handler. [INFERRED] This could reset the handset before systemd. First compare the full retained history offline with boothist.py, verifying slot wrap, transport, rule state and image identity. If supported, prioritize separate assessment of the PID 1 guard before clock exclusion. No hardware trial is released. The candidate is outside this PR.

Do not combine cold isolation with USB handover, thermal, Iris, audio, radio or watchdog changes. Leave recovery enabled. Reconsider 0036 only with evidence of the service-up path. Defer additional persistent logging until the existing records show what is missing. End PC USB network sessions before disconnecting. No sustained stress runs pending thermal review.

[Completed preparation assignment](https://github.com/Drzet/razr2022_nuc/blob/8b1bf5e7002bdefa3dc0458ea6c40ef9f6124c79/docs/NEXT_TASKS.md) · [20 December dock backlog](https://github.com/Drzet/razr2022_nuc/blob/ffad8f70e/docs/NEXT_TASKS.md) · [Current subsystem status](HARDWARE_STATUS.md)
