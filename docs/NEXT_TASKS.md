# Round 13 · Single-image Linux tree delivery · 12 December 2026

**Boot only — active.** Read [rules](../AGENTS.md), [workflow](WORKFLOW.md) and [status](STATUS.md) at the same main revision. Verify razr/boot at [2cfa9cc9](https://github.com/Drzet/razr2022_nuc/blob/2cfa9cc953b0d96dd501c80a32c2ab20047b4a83/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). All other agents paused.

## Can one temporary download deliver our own tree with stock partitions intact?

1. Follow the Round 12 pinned Nothing Phone 2 recipe through the actual packaging tools and kernel configuration or patches. Establish where the tree is stored, who selects it, whether another image or installed component is required and what evidence exists of a working boot. Distinguish a recipe flag from actual consumption. If an input cannot be verified, name it.
2. Compare with our existing v4 pair (project 31d75a7, delivery cddb2bf), component review d6b2160 and retained Round 6–9 evidence. Trace which tree the Motorola reference supplies for a v4 RAM download and what the pinned Linux kernel actually uses. Account for stock vendor_boot, DTBO, ramdisk composition, RAM banks, reservations and chosen data. Do not equate appended bytes with kernel selection.
3. Give a supported, ruled-out or unresolved decision for that recipe under the one-download constraint. If unsuitable, evaluate one existing open-source ARM64 Linux solution for supplying a board tree while preserving required firmware runtime data, only if compatible with the same constraints. Identify the actual consumer, source revision, licensing, prerequisites and smallest host-side validation that would distinguish success. No repeat PMIC matching exercise.

Commit findings in the canonical handoff only. Report SHA and recommendation. Existing evidence and public sources only. No firmware acquisition, new disassembly, CI, binary generation, partition or security changes, device commands or boot trial.
