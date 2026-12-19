# Native shell and hardware integration · 17 December 2026

> This record covers the 17 December USB-only reference and earlier experiments. See [current hardware status](HARDWARE_STATUS.md) for later dock, GPU and Debian results.

## USB-only reference on main

[First shell source](https://github.com/Drzet/razr2022_nuc/tree/8370ef414e615023805eb10610b3da2e907855d7/tools/native-shell) and [handset report](https://github.com/Drzet/razr2022_nuc/blob/8f9d35aa4c9a4ae286710ad817bb86384b2326c7/docs/notes/claude-2026-12-16-f.md) use TLMM kernel [c16cf8c8](https://github.com/Drzet/linux/commit/c16cf8c8efab18142f931a9f703bf5281098691a), producer 17033697085. Claude reports image SHA-256 `8a88addc30d900aae5b5d9260911dd16b66977244ffa11025bbd58e460ea9af6`, interactive root BusyBox 1.36.1 over ACM and successful top, dmesg and free. The report places gadget binding at 0.516 s. The private image was not independently rehashed in this review. Assignment 19 remains the independently recorded diagnostic baseline.

The imported [PID 1](../tools/native-shell/init.c) loads three modules and starts a root shell on ttyGS0. It uses the first UDC, writable sysfs and debugfs, a 30-minute timer and reboot on shell exit. It lacks the project's release and native admission checks and LED milestones. Preserve those checks in the qualified profile. The experimental packer writes a fresh v4 header. It does not independently validate the saved output. Never substitute the experimental image digest for a qualified build's manifest.

## Extended hardware work

[Source snapshot](https://github.com/Drzet/razr2022_nuc/tree/7b611f1c836796610625f79026b1e0a48d94bb02/tools/native-shell) · [Network and storage report](https://github.com/Drzet/razr2022_nuc/blob/8f9d35aa4c9a4ae286710ad817bb86384b2326c7/docs/notes/claude-2026-12-16-g.md) · [Display and Wi-Fi report](https://github.com/Drzet/razr2022_nuc/blob/8f9d35aa4c9a4ae286710ad817bb86384b2326c7/docs/notes/claude-2026-12-16-h.md) · [Patch inventory](native-shell-patches.json)

The later branch enables NCM, passwordless root SSH and automatic hardware bring-up. Keep it separate from the default USB-only profile. Do not expose its SSH service on a shared network. Any network profile needs explicit interface selection and authenticated access. Keep firmware and captures local.

| Area | Reported observation | Remaining work |
|---|---|---|
| USB network | NCM, SSH and internet through cat5 | Preserve ACM recovery. Verify disconnect and reconnect with the new init before relying on cable swaps. |
| 0001–0003 | UFS and GPT readable, modem partition mounted ro,noload, three DSPs running, battery telemetry | Confirm read-only behavior and battery capacity interpretation. |
| 0004 | UCSI device/sink detected | Host role, dongle power, Ethernet and DisplayPort remain unproven. |
| 0005 | PCIe Gen2 x1, WCN6855 hw2.1 enumerated | MHI firmware startup fails. Retain logs and enable focused diagnostics before changing firmware assumptions. |
| 0006 | Inner framebuffer console with display AXI clocks retained | Diagnostic workaround. Full DRM, GPU and external display remain open. |
| 0007 | Included in last reported boot | Confirm UFS frequency scaling in logs. |
| 0008 | WLAN enable change | No handset result in the note. |

The last reported image oneli-shell-7bde6493.img included 0001–0007. The later source also contains the ACM respawn change and 0008. Neither is established by the earlier boot. The note gives only a short image identifier. Pin the exact patch subset, configuration, module set and final image digest for each future comparison. Preserve patch authorship and licence. Drzet/linux remains the kernel source of truth. No kernel patch is promoted by this import.
