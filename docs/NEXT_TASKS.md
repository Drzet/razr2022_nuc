# Round 21 · Can Linux consume the diagnostic board description directly? · 12 December 2026

**Boot only — active. USB and other agents paused.** Read [rules](../AGENTS.md), [workflow](WORKFLOW.md) and [status](STATUS.md) at the same main SHA. Verify razr/boot at [3c9acf3c](https://github.com/Drzet/razr2022_nuc/blob/3c9acf3c52f3b805d0f6c8c23db4bd93dbf792a4/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). Read [USB Round 20](https://github.com/Drzet/razr2022_nuc/blob/b339e24e0a15c9a0ddb01d1312f0b717ac4d67ba/docs/handoffs/2026-10-13-usb-tenth-round.md).

## One decision before further prototyping

Assess one direct ARM64 Linux design for a temporary v4 download. Can Linux itself use the reviewed diagnostic DTB linked into its own Image while taking mandatory runtime data from the firmware-supplied FDT? This requires an actual early consumer. Simply appending bytes, retrying stock USB aliases and the separate U-Boot route are already covered.

1. Check pinned Drzet/linux 8358090d0078139dcb5ac47d66a441232abd3822 and maintained ARM64 mobile implementations for existing embedded-tree selection and runtime fixups. Identify exact source, revision, licensing, activation and limitations. Distinguish ARM32, EFI-only and non-ARM64 precedents. If none fits, report the smallest missing capability without implementing it.
2. Trace the first FDT consumers including early mapping, chosen/command line, entropy, CPU features, memory, reservations and initrd. Can these consumers see consistent data before any conflicting allocation or probe? Identify firmware data that must be preserved or reconciled, including dynamic or overlapping reservations and local references. Use the Round 19 archived six-tree metadata and producer 16613391660. Do not treat either as the live final tree.
3. Give a source-linked go/no-go for one offline validation. Name the earliest blocking dependency or a concrete test with a positive case and a falsifying case. Keep the separate compression, PID1 provenance and storage-isolation issues open. Do not claim a successful boot from structural compatibility.

Commit the canonical handoff only. Report SHA and recommendation. No source modifications outside that handoff, firmware retrieval, disassembly, CI, builds, packaging, device commands or handset trial.
