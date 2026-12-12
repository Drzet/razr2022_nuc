# Round 17 · Entry data and early relocation decision · 12 December 2026

**Boot only — active.** Read [rules](../AGENTS.md), [workflow](WORKFLOW.md) and [status](STATUS.md) at the same main revision. Verify razr/boot at [f88f04f8](https://github.com/Drzet/razr2022_nuc/blob/f88f04f8dc65d7f242a8203889f0954e4ae64721/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). Other agents paused.

## Can the RAM bundle survive until the reader can use it?

1. Use retained Motorola placement and composition evidence, the Round 13–16 inputs and pinned U-Boot e50b1e8715011def8aff1588081a2649a2c6cd47. Trace the ordinary temporary v4 path to the earliest consumer of the external FDT. Separate what the reference supplies, what the host injected and what is unknown on the unit. Determine whether both initrd bounds are present and readable, widths and end convention, and whether an independent mapping and intact generic bytes are supported. A saved start alone is insufficient.
2. Follow the actual qcom_defconfig startup order from entry through the first memory writes, relocation and LMB initialization. Identify which source ranges must remain live, when they become protected, and whether an existing upstream mechanism covers them before the first potential overwrite. Include FDT, outer initrd, loader, stack and scratch. Distinguish safe placement from detection after a write. No guessed physical addresses.
3. Give a source-linked go/no-go or unresolved decision for a realistic-scale host test. Use existing measured component sizes to document the gap to the toy fixture. If blocked by a missing runtime input, evaluate one existing upstream build-time packaging option that keeps the bundle with the loader and removes dependence on outer initrd discovery. Check size, lifetime and Motorola delivery prerequisites. Do not equate packaging with execution.
4. Commit the canonical handoff only. Report SHA, earliest unresolved dependency and one discriminating next test. No repeated synthetic locator run as a substitute for missing entry evidence.

Source and retained evidence only. No new firmware acquisition, disassembly, CI, port, image generation, target build, device operations or boot trial.
