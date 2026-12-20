# Oneli: internal Wi-Fi with dock Ethernet and Bluetooth

**20 December 2026 · owner-operated Razr 2022 · persistent Debian 13 · lab result, not release qualification**

On the final docked reboot, the owner confirmed internal Wi-Fi and RTL8153 dock Ethernet were both connected, and the Bluetooth keyboard worked. The boot service logged `Dock-USB-ready` before loading the Wi-Fi driver. No replug was needed on this boot.

## Working configuration

- Internal radio: WCN6855 hw2.1; `ath11k_pci`; Debian names the interface `wlp1s0` (the kernel first announces `wlan0`).
- **Profile B** from the [Wi-Fi kit handoff at 8dfc1913](https://github.com/Drzet/razr2022_nuc/blob/8dfc1913cbb9481b265624bcd60cc38159414914/docs/handoffs/wifi-kit.md): matched NFA765 `amss.bin` and `m3.bin` from linux-firmware, build `WLAN.HSP.1.1-04685-QCAHSPSWPL_V1_V2_SILICONZ_IOE-1`, plus the owner-local Motorola board and regulatory files. Stock inputs stay local; no firmware, private logs, device addresses, or network credentials are in this handoff.
- Retain the verified staged tree as `/etc/oneli/wifi-b`. It contains the nominated Wi-Fi files and preserves other boot firmware lookups through links to the read-only stock tree at `/mnt/fw/image`. The old `wifi-up` helper selects stock Wi-Fi firmware and is not part of this setup.

## Boot sequence as tested

1. The ramdisk initializes Bluetooth and the dock, copies firmware into Debian, then hands off to systemd. That copy can put the system `board-2.bin` back.
2. The local modprobe configuration blacklists the `ath11k_pci` alias so udev does not load it before firmware selection. The oneshot `oneli-wifi-b.service` runs after the udev trigger and modules-load services, before NetworkManager, and requires the retained B tree.
3. The board-file drop-in refuses to proceed if `ath11k_pci` is already loaded. If the system `ath11k/WCN6855/hw2.1/board-2.bin` is present, it compares it against the retained `board-2.bin.oneli-test-backup` and moves only an identical copy to `/run`. A mismatch stops the service; it also verifies that the original pathname is clear. This preserves the known-good Motorola `board.bin` path without deleting the backup. [The driver tries the board bundle before the single-file fallback.](https://github.com/Drzet/linux/blob/6ae444199945eae07c5e3dccec9b9e6ed33e8dd1/drivers/net/wireless/ath/ath11k/core.c)
4. The dock-wait drop-in polls for the Bridgesil USB 2 companion hub (`35d6:2510`) **and** the local dock Ethernet netdev for up to ten seconds. It starts immediately if both are visible. Timeout is nonfatal, so an undocked boot still gets Wi-Fi. This is a device-presence check, not a carrier, DHCP, or full USB settle check.
5. The service selects `/etc/oneli/wifi-b` through `firmware_class.path`, explicitly loads `qrtr_mhi` then `ath11k_pci`, and exits. NetworkManager handles ordinary Wi-Fi autoconnection. Service completion is not proof of association.

## Evidence and limits

| Check | Result |
| --- | --- |
| Automated profile B activation and scan | After correcting the runner to use `wlp1s0`: 60 seconds idle, at least 10 seconds up, fresh scan found three networks; cleanup passed. The direct health checks passed even though some higher-level timeline milestones remained unknown. |
| Real connection without Ethernet | The owner joined a saved network at 5320 MHz and remained connected after unplugging Ethernet. This establishes practical association, not a measured throughput benchmark. |
| Board-file comparison | With the system bundle present, a scan found only 2.4 GHz; after moving it aside and reloading the same B firmware, 5240 and 5320 MHz results returned. The actual selected entry of the bundle was not traced. |
| Bluetooth and Wi-Fi together | Bluetooth keyboard input failed on an intermediate run and recovered after booting with the Wi-Fi service disabled. On the final docked reboot with the guarded configuration, the keyboard worked while both network interfaces were connected. The intermediate Bluetooth failure is not attributed to a specific board file. |
| Dock detection | An earlier attached reboot showed only the USB 3 hub, without its Ethernet child or the USB 2 companion hub. A USB-C replug restored both without dropping the running Wi-Fi setup; the RTL8153 bound to `r8152`. Dock Ethernet had also been missing once with the Wi-Fi service disabled. |
| Final docked boot | Service started at 15:44:04 UTC, logged `Dock-USB-ready` that same second, and finished at 15:44:05. The dock was already ready when checked; this run does **not** prove the wait fixes the intermittent dock issue. |

## Verify or roll back

- Boot check: `journalctl -b -u oneli-wifi-b.service --no-pager`, `nmcli device status`, and `sudo iw dev wlp1s0 link`; then type on the Bluetooth keyboard. For a partial dock enumeration, capture `lsusb -t` before replugging. See [native status](../native-status.md) for the dock and charging-mode background.
- To boot without profile B, disable `oneli-wifi-b.service` and reboot with the dock connected. Leave the alias blacklist in place for an intentionally WLAN-off diagnostic boot. For a full rollback, remove only this setup’s local unit/drop-ins and alias blacklist, and restore the original board file from the retained backup if the boot copy has not already restored it. Do not change firmware selection or remove its tree while the driver is active.

No kernel build, flash, or partition change was needed for this lab result.

— Kot 🐾
