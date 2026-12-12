# Round 16 · Locate the Linux FIT bundle in a combined ramdisk · 12 December 2026

**Boot only — active.** Read [rules](../AGENTS.md), [workflow](WORKFLOW.md) and [status](STATUS.md) at the same main SHA. Verify razr/boot at [89f6f6b5](https://github.com/Drzet/razr2022_nuc/blob/89f6f6b54c9d0cea0073a6c48d2038f7e79556f3/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). Other agents paused.

## Remove the supplied FIT offset from a separate host test

1. Use retained oneli v4 composition evidence, pinned Android image tools and U-Boot e50b1e8715011def8aff1588081a2649a2c6cd47. Establish what a RAM payload can actually know about the outer initrd bounds, vendor prefix, generic component, padding and bootconfig. Separate observed facts, generic format rules and assumptions. Do not assume a fixed prefix, that FIT is last, or that boot header data survives entry.
2. Keep the two existing tests reproducible. Extend tests/boot-fit with a host-only synthetic case. Define inputs available to the reader independently of the fixture builder. Reuse existing bounded metadata or a justified build-time manifest for our own generic component. Require unambiguous length and identity, never select the first FDT magic. If no supported source of bounds exists, demonstrate that blocker and label any proposed contract conditional.
3. Exercise variable prefix lengths, optional trailing data, decoy trees, missing or ambiguous bundles and incomplete input. Use pinned FIT routines on the validated slice and confirm the selected Linux tree and exact inner ramdisk bytes. Carry the selected length through the Round 15 reservation and handoff checks. Keep placement synthetic and retain complete single-bank containment. Report any supplied values, including build-time ones.
4. Run baseline, adapted and new cases normally and with ASan/UBSan. Record commands, hashes, upstream versus project logic, limitations and verdict in the canonical handoff. Report commit SHA and the first remaining dependency for real placement.

No production loader, CI, new firmware or disassembly, target build, phone image or device operation. Stop at host evidence.
