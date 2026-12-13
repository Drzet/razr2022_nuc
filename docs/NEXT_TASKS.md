# Parallel milestones · Boot and USB

[USB assignment](#usb-ptn3222-reset-and-gpio7-validation) · [Previous queue](https://github.com/Drzet/razr2022_nuc/blob/e9d63ecac0b408482e7ed96f0d973eabc12c2a4f/docs/NEXT_TASKS.md)

## Boot · Demonstrate protected direct boot memory handling in ARM64 QEMU

Boot owns the complete emulator milestone. Continue through implementation, validation, diagnosis and fixes without coordinator check-ins. One final [handoff](https://github.com/Drzet/razr2022_nuc/blob/3bc758b1ef3354e8eb492db361c96f3c4879104d/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md) or one concrete blocker requiring outside action. [Prior queue](https://github.com/Drzet/razr2022_nuc/blob/b6c6c8e40ef9ee6652c407655ac3713266430518/docs/NEXT_TASKS.md).

### Scope

- Start Drzet/razr2022_nuc razr/boot at 3bc758b1ef3354e8eb492db361c96f3c4879104d. Own the Boot harness, synthetic inputs, focused CI, results and canonical handoff. Base a new isolated Drzet/linux branch razr/oneli-direct-qemu on 87a3382fb72119e68536469e615ea9bc8d94f3e0. Keep test-only changes to early validation, OF/memblock/CMA handling, instrumentation, config and supporting harness isolated and opt-in. Preserve default behavior, adapter fallback and [frozen inputs](https://github.com/Drzet/razr2022_nuc/blob/f9650c4427bb7eed8fc4bce0d8e284d7543edecf/docs/NEXT_TASKS.md).
- Reuse the [policy](https://github.com/Drzet/razr2022_nuc/blob/3bc758b1ef3354e8eb492db361c96f3c4879104d/docs/boot/round52-reservation-policy.md), [fixtures](https://github.com/Drzet/razr2022_nuc/blob/3bc758b1ef3354e8eb492db361c96f3c4879104d/tests/boot-single/round53-feasibility.md) and existing QEMU infrastructure. Scoped automated kernel builds and QEMU runs are authorized under WORKFLOW. No handset work, deployable phone images, firmware downloads, branch merges, release promotion or changes to shared contracts.
- Deliver a reproducible test-only direct path with actual ARM64 OF parsing, fixed no-map protection, checked header protection before dynamic allocations, all required registrations and CMA activation. Verify final x0 tree, sparse RAM backing, loader bounds, resolved CMA capacity and alignment. Keep adapter substitution off.

### Acceptance

Show baseline and alternate-fit reaching an observable post-activation success point with all 14 required pools and independent interval and attribute checks. Show rejection at the correct stage for exhaustion, partial overlap, injected registration failure and activation failure before unsafe release or use. Distinguish intentional stops from timeouts. Record exact sources, configs, commands, CI runs and decisive logs. Fix in-scope failures independently. If blocked, preserve partial progress and state the smallest external decision needed. No emulator result clears the hardware hold.

## USB PTN3222 reset and GPIO7 validation

**Active independently of Boot.** The owner has downgraded the GPIO7 hold. Use the [decision and evidence](STATUS.md#gpio7-decision) as the working assumption. No BUK datasheet or new measurement is required to complete this offline milestone. Deliver one tested driver correction and a reproducible GPIO7 candidate for Boot to integrate.

- Pin this main revision and follow AGENTS.md and [WORKFLOW](WORKFLOW.md). Start Drzet/razr2022_nuc razr/usb at [b83b075a433d418da282d5085a0919a541df25e1](https://github.com/Drzet/razr2022_nuc/blob/b83b075a433d418da282d5085a0919a541df25e1/docs/handoffs/2026-10-13-usb-tenth-round.md). Read [R50 lines 1–49](https://github.com/Drzet/razr2022_nuc/blob/9186798746d5cc8c895fca7280a26dd2ee4af20e/docs/handoffs/2026-10-13-usb-tenth-round.md#L1-L49). Reuse [R49 producer](https://github.com/Drzet/razr2022_nuc/blob/e9a7ffd3b1218411c50aba01c00b3a393a56c25c/tests/boot-single/round49-summary.json) unchanged. Check only relevant upstream, pending, mobile and vendor deltas. Record pins, licences and gaps.
- Create isolated Drzet/linux razr/usb-ptn3222-reset from 87a3382fb72119e68536469e615ea9bc8d94f3e0. Own only drivers/phy/phy-nxp-ptn3222.c there. On razr/usb own tests/usb/, docs/usb/, the canonical handoff and, if needed, a path-filtered .github/workflows/usb-ptn3222-reset.yml. Reuse scoped CI first. Boot retains all shared DTS and integration ownership.
- Fix the ignored GPIO setter results on the Oneli path, including release, abort and exit. Prevent I²C access after failed release. Preserve the primary error, report cleanup failures and keep state accurate for retry. Address failed assertion before rail shutdown explicitly. Preserve generic behaviour, active-low polarity, rail order, voltages, timing, ID policy and tuning.
- Reproduce the R49 default pinctrl link for PM8350C GPIO7 on a disposable build copy of the pinned Oneli DTS using the existing R48/R49 work. Supply Boot the exact reproducible transformation and readback. No shared DTS edits, forced level, GPIO hog or speculative rail changes.

### USB acceptance

1. Extend tests/usb/ptn3222/test_driver.py with actual setter return semantics. Exercise normal operation, acquisition and release errors, failed assertion during abort/exit, rail and I²C failures, cleanup and retry. Check raw active-low levels, vote order, no false success and generic regressions. Test both inherited output values through the relevant SPMI programming paths, including invalid VIN and write failures. Distinguish mocked evidence from hardware.
2. Run cheap checks first, then scoped automatic ARM64 driver object and temporary board DTB builds. Validate the actual compiled instance against relevant pinned schemas and read back the GPIO provider, pin, flags, default state, supplies, repeater, PHY and peripheral controller chain. Include negative controls. Report existing diagnostics separately. No full Image, combined candidate or phone packaging.
3. Own debugging and fixes through completion without interim approvals. Recheck main and branch heads. Replace [the canonical handoff](https://github.com/Drzet/razr2022_nuc/blob/b83b075a433d418da282d5085a0919a541df25e1/docs/handoffs/2026-10-13-usb-tenth-round.md) once with exact SHAs, commands, hashes, CI evidence, remaining uncertainties and Boot integration instructions, or a concrete external blocker with preserved progress. Summarise what changed, what remains unknown and any owner decision. Stop.

No handset access, firmware retrieval, merges, promotion, changes to Boot fixtures, shared contracts or other subsystems. No claim of electrical validation or enumeration.

## Other owners

Userspace paused at [2462f43961b97e556376b0cf46f1a26cd1791f6f](https://github.com/Drzet/razr2022_nuc/blob/2462f43961b97e556376b0cf46f1a26cd1791f6f/docs/handoffs/2026-10-11-userspace-debian.md). Coordinator retains the hardware hold including actual loader fixups, DDR and secure ownership, rollback and recovery. No review or test authorizes a handset operation.
