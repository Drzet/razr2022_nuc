# Stock Android retention comparison · Owner-operated

[Previous queue](https://github.com/Drzet/razr2022_nuc/blob/cb0f8b1d050ce328842c42c1f174a0792bab0fd3/docs/NEXT_TASKS.md) · [N1 review](STATUS.md) · [Recovery](RECOVERY.md)

One stock-to-stock comparison on the known Oneli build and slot A. Owner runs [oneli-retention.py](../scripts/oneli-retention.py) on Mint with Python 3 and ADB after saving work and connecting only the unlocked, authorised Oneli. No agent device access. Type REBOOT only to consent to one ordinary Android restart after baseline capture. Unlock Android after restart. Stop on mismatch, access failure or timeout. No automatic retries or recovery changes.

The script compares SYSTEM_LAST_KMSG records and checks console-ramoops file visibility. It retains private logs under the owner's home directory. Report only the terminal summary, never raw logs or identifiers. A fresh kernel log with previous shutdown evidence supports retention on this path. Empty, stale or inaccessible records are inconclusive. Review evidence before choosing N1. No proof of custom reset retention.

Host validation used mocked ADB for fresh, empty, unchanged, denied, wrong slot, cancellation, multiple devices and timeout. No handset result yet. Android 14 [DropBox output reference](https://github.com/aosp-mirror/platform_frameworks_base/blob/299fe6f5d6fc6f1af7c3411dcf4e5efdf7217368/services/core/java/com/android/server/DropBoxManagerService.java#L644-L778). Script SHA256 b927b755d9621f0c256c0a945044ddc48b9324b4c13321b5653226f87c10094a.

Boot, USB and Userspace remain paused. No custom image, Fastboot, root, firmware download, flash, slot changes, rebuild or promotion. Preserve the accepted candidate. Leave B untouched.

## Coordinator follow-up

At the next review check new dated notes on [claude/notes](https://github.com/Drzet/razr2022_nuc/tree/claude/notes/docs/notes) since [21e65940](https://github.com/Drzet/razr2022_nuc/blob/21e659405dcacc8fe38c40e5be7e0c86a8831084/docs/notes/claude-2026-12-13.md) as advisory input. Only this queue assigns work. Review stock log retention and the N1 design before selecting a diagnostic build. Any dependent Userspace assignment needs the exact new release, tested evidence and a frozen diagnostic interface. Keep B parked and preserve existing recovery requirements.
