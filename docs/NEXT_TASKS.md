# Round 47 · Recovery and native boot feasibility

Dedicated Debian NUC. Target a RAM-only ACM shell on A. B is parked. Round 46 is closed. No phone commands, flashing, slot changes, new kernel builds or adapter implementation. All other streams paused. Use [workflow](WORKFLOW.md) and [status](STATUS.md).

## Independent assignments

- **Recovery / coordinator** on main. Verify the pinned XT2251-1 package, XML operations, partition geometry, AVB metadata and recovery dependencies. Deliver a portable, offline-verifiable recovery inventory and a go/no-go decision. Resolve variant and rollback evidence separately from archive integrity. Own docs/RECOVERY.md and scripts/oneli_recovery.py.
- **Boot** on razr/boot at f41dea7d71c1b78aed882f063584025e94bc3b7b. Use [the host comparison](RECOVERY.md) as input. Specify Motorola v4 native vendor_boot plus a paired path-based overlay, selection IDs and fallback behavior. Address the three missing static ranges, runtime carveouts, early adapter configuration and safe Fastboot return. Do not repeat the host controls. Compare temporary kernel with matched set. Supply a field-level plan and negative tests. Update only [canonical handoff](https://github.com/Drzet/razr2022_nuc/blob/f41dea7d71c1b78aed882f063584025e94bc3b7b/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md) on that branch.
- **USB** on razr/usb at 6f87f7c98bac6012f7fd4421632585d80eb144b3. Compare Diting patches 0001 and 0003–0006 against Oneli clocks, rails, PHY, I2C repeater and peripheral controller. Identify the first missing dependency and evidence needed. No shared DTS edits. Update only [canonical handoff](https://github.com/Drzet/razr2022_nuc/blob/6f87f7c98bac6012f7fd4421632585d80eb144b3/docs/handoffs/2026-10-13-usb-tenth-round.md) on that branch.
- **Userspace** on razr/userspace at 34738cd0963c9adb653ed0d96f08b5f31605cdd9. Specify RAM-only PID 1, ACM gadget dependencies, capture of native marker and kernel identity, bounded failure exit to Fastboot and host observation. Defer NCM and storage. Update only [canonical handoff](https://github.com/Drzet/razr2022_nuc/blob/34738cd0963c9adb653ed0d96f08b5f31605cdd9/docs/handoffs/2026-10-11-userspace-debian.md) on that branch.

## Inputs and stop condition

Use Drzet/linux 87a3382fb72119e68536469e615ea9bc8d94f3e0 for comparison, [PVT3 evidence](boot/evidence/oneli-stock-composed-pvt3-2026-12-13.json), [stock reference](https://github.com/Drzet/razr2022_nuc/blob/c0a2ae91156f14d9000c9a159cd3178fd31fbb0b/docs/vpu/2026-10-11-public-stock-boot-dtbo.md) and [Diting](https://github.com/royka1/diting-ubuntu/tree/e6dca265ed0dc253b1ff2880064ba22cd1194d77). No Xiaomi IDs or installation steps assumed transferable. Preserve existing Test 9 inputs and avoid dependence on its private template.

Deliver a reproducible clean-host record, blockers and smallest validation proposal. Coordinator reviews all four results before integration. Readiness for offline packaging does not authorize hardware testing.
