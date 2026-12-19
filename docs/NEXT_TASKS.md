# Next tasks · 19 December 2026

Claude is sole coder and coordinator until further notice (see [AGENTS.md](../AGENTS.md)). Current state: [STATUS.md](STATUS.md). The previous task list is in [history/NEXT_TASKS-2026-12-18.md](history/NEXT_TASKS-2026-12-18.md).

## Not working yet / next

- **Charger mode:** stay minimal when the bootloader boots because a charger was plugged in.
- **Dock hot-plug:** plugging the dock in while running lands devices on USB 2 (USB 3 works at boot).
- **Wi-Fi:** WCN6855 reaches mission mode with stock `amss20.bin`, QMI/BDF OK, `wlan0` appears, but the firmware asserts ~0.7 s after the first vdev create. `ath11k_pci` is blacklisted. See [note m](notes/claude-2026-12-18-m.md).
- **mDNS.**
- **Internal panel.**
- **Audio:** DP audio needs ADSP AudioReach plus a sound-card DT. USB audio via the dock is a quick alternative.
- **Hardware video decode:** Venus/Iris not enabled (4K currently plays with software decode).
- **Volume-up key.**
- **Modem.**
- **Bluetooth address:** a real address only via a local overlay, never committed.
- **Dock/PC cycles** with patch 0010.
