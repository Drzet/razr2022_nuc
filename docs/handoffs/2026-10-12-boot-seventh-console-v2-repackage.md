# Boot · Round 50 · Source review

**Open risk** [INFERRED] A dynamic pool can take a header-only reservation before early OF processing protects it. The fallback adapter mirrored uncovered ranges. Direct boot loses that protection.

Use Drzet/linux `87a3382fb72119e68536469e615ea9bc8d94f3e0`. The [host projection](../../tests/boot-single/round49-summary.json) covered 35 fixed spans, including 34 no-map, and passed 22 checks. It did not establish runtime placement. Preserve all 42 active native spans. The 14 pool requests total 468 MiB. Five placeholders have no static extents. Actual DDR, secure allocations, RMTFS, loader selection, initrd bounds and recovery remain open.

For the ordering test use the pinned memblock simulator and an independent interval check. Compare the same synthetic input with and without early protection. Keep firmware observations distinct from fixtures. No kernel changes or hardware approval.

[Full review at 75f90670](https://github.com/Drzet/razr2022_nuc/blob/75f90670b22009c93941127dfbfcb87f3760a13a/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md#L3-L75) · [Earlier evidence](history-boot-through-r50.md) · [Current assignments](https://github.com/Drzet/razr2022_nuc/blob/main/docs/NEXT_TASKS.md)
