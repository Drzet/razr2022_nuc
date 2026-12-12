# Round 19 · Direct Linux diagnostic feasibility · 12 December 2026

**Boot only — active.** Read [rules](../AGENTS.md), [workflow](WORKFLOW.md) and [status](STATUS.md) at the same main SHA. Verify razr/boot at [348e911d](https://github.com/Drzet/razr2022_nuc/blob/348e911d8b096e1b94fea5f9a2f51bc9aec48a8b/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). Other agents paused.

## Can one temporary v4 download give a Linux-specific signal without a second loader?

Evaluate a narrower goal than a complete board port. Consider the pinned mainline ARM64 Image entering directly with the firmware-selected stock tree and stock vendor components unchanged. No appended replacement tree, custom vendor_boot, U-Boot, new PMIC matching or UART. Do not assume the stock tree is mainline-compatible.

1. Reuse the retained stock base 0 / overlay 3 metadata, Round 11 measurements, earlier stock binding audit, USB/display handoffs and actual diagnostic kernel 8358090d and configuration. Separate firmware selection assumptions from verified Linux behaviour. Map the earliest required CPU, memory, reserved regions, interrupt controller, timer and PSCI interfaces to actual compatible strings and enabled drivers. Name any missing evidence or conflicting bindings and stop short of declaring hardware safety.
2. Trace how the stock vendor ramdisk, generic archive, boot arguments and bootconfig would affect a diagnostic entry point. Check for stock init conflicts, storage access and whether a signal could occur before any Android userspace or persistent writes. Check the existing USB serial and display options against that early stage. Require a positive Linux-specific observation distinguishable from the bootloader, elapsed time or a generic reboot.
3. Give a source-linked decision for a minimal offline validation of this route. If blocked, identify the first decisive dependency and one practical way to resolve it. Do not repeat the U-Boot measurement or propose a blind handset retry. Distinguish a missing observation from a demonstrated incompatibility.

Commit the canonical handoff only. Report SHA, verdict and smallest useful next test. Retained artifacts and public sources only. No CI, firmware extraction, new disassembly, kernel/DT changes, image build, phone operations or partition changes.
