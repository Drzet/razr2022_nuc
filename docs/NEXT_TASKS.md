# Next tasks · 19 December 2026 (evening)

Claude is sole coder and coordinator until further notice (see [AGENTS.md](../AGENTS.md)). Current state: [STATUS.md](STATUS.md); detailed working notes: [native-status.md](native-status.md). The previous task list is in [history/NEXT_TASKS-2026-12-18.md](history/NEXT_TASKS-2026-12-18.md).

## Now

1. **Clean lab build** (trimmed module set, USB Wi-Fi stick driver): build, flash, `push-modules`, test for a while.
2. **alpha1:** `RELEASE=1` build, final test round, update [releases/oneli-linux-alpha1.md](releases/oneli-linux-alpha1.md), firmware licence check before anything public, tag.

## Deferred

- **Why Bluetooth start-up during the parallel Debian boot reset the phone** (avoided by starting BT in the ramdisk). Leads and the next check are in native-status.md.
- **Built-in Wi-Fi:** WCN6855 reaches mission mode, but the firmware asserts ~0.7 s after the first vdev create; `ath11k_pci` not loaded. See [note m](notes/claude-2026-12-18-m.md).
- **Rare USB-C stall** after a reboot with the dock attached (avoided by starting Linux in place from charging mode).
- **4-lane DisplayPort** (1440p@144 on a DP input).
- **USB-C → DP adapter** (black picture, AUX dies).
- **Audio** (DP audio needs ADSP AudioReach; USB audio via the dock works).
- **Internal panel, hardware video decode, volume-up, modem, mDNS, suspend.**
- **Bluetooth address:** a real address only via a local overlay, never committed.
