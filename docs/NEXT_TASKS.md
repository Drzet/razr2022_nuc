# Round 10 · Offline device-tree compatibility test · 12 December 2026

**Boot only — active.** Read [rules](../AGENTS.md), [workflow](WORKFLOW.md) and [status](STATUS.md) at the same main revision. Verify razr/boot at [ea82dc77](https://github.com/Drzet/razr2022_nuc/blob/ea82dc775aafe89f3198f658fa20126e13c04af4/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). All other agents paused.

## Can an oneli-specific tree satisfy selection without needing an incompatible stock overlay?

1. Reuse the [producer DTB](https://github.com/Drzet/razr2022_nuc/actions/runs/48963434302/artifacts/16613391660), [Round 9 evidence](https://github.com/Drzet/razr2022_nuc/actions/runs/48987089370/artifacts/16622505267), pinned stock base and overlay metadata, public board sources and existing project tools. Check input hashes. Establish which tuples are supported by evidence for this handset and which remain ambiguous. Do not infer revision or board values from the marketing name.
2. Run a small reproducible host test on metadata only. Include the unchanged candidate, missing or malformed ID, wrong SoC, and source-backed positive controls. Distinguish SoC eligibility from full base match and whether an overlay is required. Check required overlay targets against the candidate if applicable. Report unknown conditions explicitly. Do not apply a stock overlay or assume a passing host test predicts a handset boot.
3. Commit the focused host test and results in the canonical handoff on razr/boot. Report exact input and output SHAs, tests and a decision. If no unambiguous compatible tuple is established, name the minimum read-only stock evidence needed and check feasibility against earlier ADB restrictions. Stop before any packaging change.

No fresh firmware fetch, disassembly, CI job, kernel or DTB modification, device command or image build. Preserve original artifacts. No proprietary inputs in git.
