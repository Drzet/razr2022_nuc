# Round 52 · Direct boot reservation policy

Coordinator owns main. Ordinary project chats own subsystem work. GitHub is the handoff record. No new Work sessions, handset operations, firmware downloads, kernel builds, deployable images or writes to A or B. Preserve [the frozen test contract](https://github.com/Drzet/razr2022_nuc/blob/f9650c4427bb7eed8fc4bce0d8e284d7543edecf/docs/NEXT_TASKS.md). Comparison kernel 87a3382fb72119e68536469e615ea9bc8d94f3e0.

## Boot only · Offline source review

Use razr/boot at [920f3a17044492ea902e4b5f135fda5682d5dbca](https://github.com/Drzet/razr2022_nuc/blob/920f3a17044492ea902e4b5f135fda5682d5dbca/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). Read the Round 51 handoff and results. Do not rerun them.

Determine whether a direct native tree can enforce the accepted early protection and failure checks with the pinned kernel. Trace header and fixed reservation handling, dynamic allocation, setup failure propagation and subsequent consumers. Compare static mirrors with a kernel ordering change and the adapter fallback. Address partial overlaps, no-map semantics, loader-added spans unknown at build time and duplicate reservations. Separate what can be enforced offline from what requires runtime evidence. Cite pinned paths and lines, relevant prior art and gaps. Recommend the smallest viable approach or a precise blocker and one discriminating follow-up test. Do not assume firmware values or propose a deployable tree.

Own only docs/boot/round52-reservation-policy.md and the linked Boot handoff. Documentation only. No kernel or DTS changes, CI, builds, downloads of firmware, images or device work. Verify the published handoff and stop.

USB paused at [b83b075a433d418da282d5085a0919a541df25e1](https://github.com/Drzet/razr2022_nuc/blob/b83b075a433d418da282d5085a0919a541df25e1/docs/handoffs/2026-10-13-usb-tenth-round.md) pending external reset evidence. Userspace paused at [2462f43961b97e556376b0cf46f1a26cd1791f6f](https://github.com/Drzet/razr2022_nuc/blob/2462f43961b97e556376b0cf46f1a26cd1791f6f/docs/handoffs/2026-10-11-userspace-debian.md). Coordinator retains the hardware hold including actual loader fixups, DDR and secure ownership, rollback and recovery. No review or test authorizes a handset operation.
