# Round 8 · Motorola device-tree handling · 12 December 2026

**Boot only — active.** Read [rules](../AGENTS.md), [workflow](WORKFLOW.md) and [status](STATUS.md) at the same main revision. Confirm razr/boot tip [8ee8e466](https://github.com/Drzet/razr2022_nuc/blob/8ee8e466dd97e93f42d1b4f6e1c83ddeabdb7164/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). All other agents paused.

## Resolve two gaps in the public oneli reference

1. Reuse the Round 6 pinned inspector, reference PE SHA-256 `5e6db9577a35ec5a5e9c848e271e13048b9ba71a47311d64f0a29b78500eb3ca`, Round 7 input geometry and existing evidence. Check retained sources first. If missing, one bounded automatic static extraction job is authorized using the existing pinned source and read-only workflow on razr/boot. Limit changes to the existing analyzer, focused tests, workflow and canonical handoff. Preserve historical checks and outputs, validate bounds and identity failures locally, retain new derived evidence with manifest and provenance. No firmware payload in outputs or git.
2. Follow 0x66128 → 0x67ef0 and 0x692a4 → 0x73820 in the reference. Verify roles first. Trace only relevant helpers for v2 single-FDT selection, DTBO condition and fallback, then memory-node lookup, bank replacement and error handling. Apply the verified candidate fields. Identify any conditions that still depend on runtime firmware inputs.
3. Give a source-linked decision for each stage with instruction offsets, branch conditions and consequences. Distinguish reference behaviour from the live unit. If a mismatch is proven, propose the smallest offline test. Otherwise name one feasible discriminating observation without UART, or explain exactly what remains inaccessible. No repeat comparator survey.

Monitor any run to completion, verify artifacts and report SHAs, run link, hashes and unresolved conditions in the canonical handoff. Stop there. No kernel build, image changes, guessed IDs or RAM ranges, device commands or security changes.
