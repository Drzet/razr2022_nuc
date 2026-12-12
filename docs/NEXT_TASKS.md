# Round 7 · oneli device-tree compatibility · 12 December 2026

**Boot only — active.** Read [status](STATUS.md), [rules](../AGENTS.md) and [workflow](WORKFLOW.md) on the same coordinator main revision. Use razr/boot from [d5974e0b](https://github.com/Drzet/razr2022_nuc/blob/d5974e0bcad44c732622a1b026b328912ed6d38c/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). Verify the current tip before editing. Update the canonical handoff only.

## Decision needed before another trial

Can the observed firmware select the single embedded v2 oneli DTB and populate usable RAM? Determine whether there is an actionable incompatibility or a missing observation. No further work on the literal OKAY string.

1. Reuse [recovered evidence](https://github.com/Drzet/razr2022_nuc/actions/runs/48982327444/artifacts/16620660881), [actual producer DTB](https://github.com/Drzet/razr2022_nuc/actions/runs/48963434302/artifacts/16613391660), existing October reviews and stock board sources. Verify input hashes. Distinguish the raw single-DTB path from table or appended DTBs, base selection from overlay matching and bootloader fixups from kernel defaults.
2. Check whether missing Qualcomm board/MSM identification fields actually preclude selection on this path and whether the zero-sized memory node is populated or superseded before use. Compare a documented successful related-device path only if relevant. Separate direct Motorola evidence, comparator behaviour and unknowns. Do not copy guessed IDs, overlays or physical RAM ranges.
3. Return a decision for each question with sources. If unresolved, identify the smallest missing observation and how each possible result would change our next experiment. Do not repeat earlier general analysis. If a concrete incompatibility is demonstrated, specify a minimal offline validation plan and preserve the original candidate unchanged.

Report the main and handoff SHAs and stop. No fresh firmware retrieval, disassembly run, CI, rebuild, device commands or security changes. Other agents paused. The coordinator will review any owner-supplied previous-boot log independently.
