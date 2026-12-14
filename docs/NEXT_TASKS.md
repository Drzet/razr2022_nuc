# Coordinator · Stock A recovery rehearsal

Sol coordinates. Boot6's [combined N2 design review](https://github.com/Drzet/razr2022_nuc/blob/b9da36898c070d16cbeffc024b43704d073f7d65/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md) is accepted for design scope. Preserve the verified private N1 image. No N2 patch or splash write is part of this rehearsal. All subsystem agents are paused.

The owner requested proceeding to hardware tests after review. Start with the stock-only recovery rehearsal described in [RECOVERY](RECOVERY.md) and the pinned [Boot recovery matrix](https://github.com/Drzet/razr2022_nuc/blob/a555411ffca1f416e408030932ee01082c2f9ce0/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). Confirm stock Android A metadata read-only. When the owner enters bootloader Fastboot using the known key sequence, verify the same handset, bootloader mode, active and healthy A, and snapshot state. Return normally to stock Android A only from a verified acceptable state. Recheck boot completion, slot, build and verification metadata. Stop on any unexpected or ambiguous state and report sanitized evidence.

No experimental image, calibration payload, partition or slot change, firmware download or publication. Leave B untouched. Recovery from a hung experimental kernel and timing calibration remain separate scopes.
