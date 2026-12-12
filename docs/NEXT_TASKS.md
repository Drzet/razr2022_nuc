# Round 22 · Host test for a single early device tree · 12 December 2026

**Boot only — active.** Read [rules](../AGENTS.md), [workflow](WORKFLOW.md) and [status](STATUS.md) at the same main SHA. Verify razr/boot at [7f3fd585](https://github.com/Drzet/razr2022_nuc/blob/7f3fd5854422744943eeca322ca42789b51f0457/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). Other agents paused.

## Agreed interface and scope

Implement one offline proof under tests/ on the project branch. Reuse pinned libfdt routines and existing host fixtures where suitable. No kernel changes. Inputs are a read-only diagnostic template, a bounded synthetic firmware FDT and caller-owned, disjoint, aligned output/scratch buffers with explicit capacities. Use synthetic data for runtime values. Verify the actual ADSP and SPI reference collision against producer 16613391660 and the retained six-tree export at c0a2ae91156f14d9000c9a159cd3178fd31fbb0b. Do not treat either as a live handoff.

Return one checked result shared by both simulated consumers or an explicit error with no published output. No heap allocation in the adapter. Keep the fixture schema narrow and reject unsupported inputs. This is a feasibility test, not a production merger.

1. Exercise two disjoint RAM banks, usable limits, valid initrd bounds, static and no-map exclusions and a dynamic pool with constrained placement. Demonstrate how header exclusions are protected before dynamic allocation given the pinned Linux order. Reject a pool restricted to excluded space before allocation. Include an independent check of actual output ranges. Identify any simulated allocator behaviour.
2. Keep diagnostic devices, aliases and local references. Resolve the ADSP target by verified identity and reject a stale numeric reference. Show consistent bootargs in both views and single consumption of a synthetic seed without exposing it in logs. Specify ownership of writable inputs and any remaining original seed copy.
3. Include malformed bounds, overlaps, insufficient workspace and wrong-reference controls. Report output and scratch sizes, tests and limits. Keep early ARM64 mapping, lifetime, real entropy and final firmware data explicitly unverified.
4. Run normal and ASan/UBSan tests locally, record pinned dependencies, exact commands and results in the canonical handoff, commit and report SHA and recommendation. Stop at the first unsupported requirement if the interface needs redesign.

No CI, new firmware retrieval, disassembly, kernel/board edits, boot images, device operations or handset trial.
