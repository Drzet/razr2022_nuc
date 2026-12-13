# Milestone · Demonstrate protected direct boot memory handling in ARM64 QEMU

Boot owns the complete emulator milestone. Continue through implementation, validation, diagnosis and fixes without coordinator check-ins. One final [handoff](https://github.com/Drzet/razr2022_nuc/blob/3bc758b1ef3354e8eb492db361c96f3c4879104d/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md) or one concrete blocker requiring outside action. [Prior queue](https://github.com/Drzet/razr2022_nuc/blob/b6c6c8e40ef9ee6652c407655ac3713266430518/docs/NEXT_TASKS.md).

## Scope

- Start Drzet/razr2022_nuc razr/boot at 3bc758b1ef3354e8eb492db361c96f3c4879104d. Own the Boot harness, synthetic inputs, focused CI, results and canonical handoff. Base a new isolated Drzet/linux branch razr/oneli-direct-qemu on 87a3382fb72119e68536469e615ea9bc8d94f3e0. Keep test-only changes to early validation, OF/memblock/CMA handling, instrumentation, config and supporting harness isolated and opt-in. Preserve default behavior, adapter fallback and [frozen inputs](https://github.com/Drzet/razr2022_nuc/blob/f9650c4427bb7eed8fc4bce0d8e284d7543edecf/docs/NEXT_TASKS.md).
- Reuse the [policy](https://github.com/Drzet/razr2022_nuc/blob/3bc758b1ef3354e8eb492db361c96f3c4879104d/docs/boot/round52-reservation-policy.md), [fixtures](https://github.com/Drzet/razr2022_nuc/blob/3bc758b1ef3354e8eb492db361c96f3c4879104d/tests/boot-single/round53-feasibility.md) and existing QEMU infrastructure. Scoped automated kernel builds and QEMU runs are authorized under WORKFLOW. No handset work, deployable phone images, firmware downloads, branch merges, release promotion or changes to shared contracts.
- Deliver a reproducible test-only direct path with actual ARM64 OF parsing, fixed no-map protection, checked header protection before dynamic allocations, all required registrations and CMA activation. Verify final x0 tree, sparse RAM backing, loader bounds, resolved CMA capacity and alignment. Keep adapter substitution off.

## Acceptance

Show baseline and alternate-fit reaching an observable post-activation success point with all 14 required pools and independent interval and attribute checks. Show rejection at the correct stage for exhaustion, partial overlap, injected registration failure and activation failure before unsafe release or use. Distinguish intentional stops from timeouts. Record exact sources, configs, commands, CI runs and decisive logs. Fix in-scope failures independently. If blocked, preserve partial progress and state the smallest external decision needed. No emulator result clears the hardware hold.

## Other owners

USB paused at [b83b075a433d418da282d5085a0919a541df25e1](https://github.com/Drzet/razr2022_nuc/blob/b83b075a433d418da282d5085a0919a541df25e1/docs/handoffs/2026-10-13-usb-tenth-round.md) pending external reset evidence. Userspace paused at [2462f43961b97e556376b0cf46f1a26cd1791f6f](https://github.com/Drzet/razr2022_nuc/blob/2462f43961b97e556376b0cf46f1a26cd1791f6f/docs/handoffs/2026-10-11-userspace-debian.md). Coordinator retains the hardware hold including actual loader fixups, DDR and secure ownership, rollback and recovery. No review or test authorizes a handset operation. Resume either only for an independent deliverable with sufficient inputs.
