# Oneli queue · 22 December 2026

| Owner | Current scope | Exit condition |
|---|---|---|
| Owner → Astra | [Read-only collection](handoffs/oneli-cold-start-prep-2026-12-22.md#1-evidence) only. No reboot. | Review boot IDs, source times, controls, baseline, slot and recovery as specified in [STATUS](STATUS.md). |
| Astra | [Section 6](notes/reset-loop-review-2026-12-22.md#6-coordinator-follow-up--astra--22-december-2026) governs cold tests. Step 3 pending. | Decide whether clock exclusion can distinguish a change from baseline. If neither driver binds normally, do not spend starts on a redundant exclusion. |
| Claude | Cold preparation accepted offline at 3c65e0f. [Independent integration review](COORDINATOR_HANDOVER.md) awaits relay. | Report discrepancies and missing evidence. No change to test order. |
| Camera and fingerprint agents | Continue existing assignments and pins. | Separate handoffs and shared-resource review before integration. |
| Other agents | [Prepared work packages](ASSIGNMENTS.md) await individual owner relay. Previous Sol assignments closed at recorded scope. | No duplicate builds or live tests. |

Do not combine cold isolation with USB handover, thermal, Iris, audio, radio or watchdog changes. Leave recovery enabled. Reconsider 0036 only with evidence of the service-up path. Defer additional persistent logging until the existing records show what is missing. End PC USB network sessions before disconnecting. No sustained stress runs pending thermal review.

[Completed preparation assignment](https://github.com/Drzet/razr2022_nuc/blob/8b1bf5e7002bdefa3dc0458ea6c40ef9f6124c79/docs/NEXT_TASKS.md) · [20 December dock backlog](https://github.com/Drzet/razr2022_nuc/blob/ffad8f70e/docs/NEXT_TASKS.md) · [Current subsystem status](HARDWARE_STATUS.md)
