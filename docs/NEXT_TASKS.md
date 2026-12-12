# Round 15 · Preserve firmware memory exclusions in the host fixture · 12 December 2026

**Boot only — active.** Read [rules](../AGENTS.md), [workflow](WORKFLOW.md) and [status](STATUS.md) at the same main revision. Verify razr/boot at [ea471c2f](https://github.com/Drzet/razr2022_nuc/blob/ea471c2fb7b24d5599c4e1d9f267b8d6b0e03be2/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). Other agents paused.

## Can one host-only adaptation protect both exclusions through allocation and Linux handoff?

1. Keep the Round 14 unmodified baseline reproducible. Extend tests/boot-fit only and update the canonical handoff. Reuse pinned U-Boot and libfdt routines. Keep the synthetic FIT offset and initrd inputs explicit. Automatic bundle discovery and target relocation remain separate open questions.
2. Use the external firmware tree for reservations before simulated payload placement. Exercise the actual upstream LMB reservation and allocation logic where feasible. Test attempts inside each exclusion, a bank hole and a valid range. Report requests separately from enforcement. If actual enforcement cannot run, identify the missing dependency and leave it unverified.
3. In a separate positive case transfer the synthetic header reservation and static no-map region to the distinct Linux tree using the smallest host-side fixup. Preserve existing Linux reservations, devices, local references, both banks, hole and inner initrd. Handle duplicate entries idempotently and reject unsupported conflicts or invalid ranges before handoff. Carry only the explicitly tested chosen marker, never wholesale stock chosen data or foreign phandles. State what is fixture-specific.
4. Retain the original negative controls. Check missing exclusions, overlap, stale references and bounds independently. Run normal and ASan/UBSan tests, report output hashes, upstream versus project code and remaining limitations. Commit the fixture and handoff, report SHA and decision.

No production port, firmware extraction, CI, target build, phone image or device operation. Host success alone cannot establish safe relocation or boot on oneli.
