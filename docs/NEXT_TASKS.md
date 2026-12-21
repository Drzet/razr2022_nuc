# Oneli · 20 December 2026 · dock reliability

Astra coordinates. The [Wi-Fi investigation](WIFI_REVIEW_2026-12-20.md) is closed at lab scope. Both Sol agents stand down. Preserve the [previous assignments](https://github.com/Drzet/razr2022_nuc/blob/25b321c2c73e066d77dcf9222ac21f4c0d56de97/docs/NEXT_TASKS.md). The priorities below grant no device access or deployment authority. The owner runs hardware tests.

## 1. Resolve the PC-to-dock reset before alpha1

[Engineering record](https://github.com/Drzet/razr2022_nuc/blob/8d6882976a8f5101d7744a95c1e2a2e6c944f98a/docs/native-status.md) reports three resets in three transitions with queued USB gadget traffic and none in four clean controls. In the isolation run the handset survived 30 seconds unplugged and reset on dock insertion. A reboot loop followed one incident. Empty pstore and missing journal entries leave the failing code path unknown.

**Interim practice.** End USB network sessions before unplugging. A closed client can leave the phone retransmitting queued data. Prefer dock Ethernet or internal Wi-Fi for diagnostics. Avoid repeated known-failing transitions without working evidence capture.

- Review ongoing USB teardown work before starting another patch. Trace the order of NCM disconnect, request completion, UDC shutdown, the 0026 role-switch hook and DWC3 host startup. [INFERRED] Outstanding gadget work may overlap the switch. Check upstream fixes, including b2fdb6d0, against the exact tree. A mutex lifetime fix alone does not establish the cause.
- First verify the running configuration, lockup detector availability and whether ramoops has usable reserved memory and survives reboot. Record monotonic role, UDC, network queue and controller events independently of the disappearing USB connection. Prefer one diagnostic build with separately identifiable changes. Keep a bootable fallback.
- Use existing failed runs as the baseline. If evidence still requires another observation, limit it to one supervised transition after capture and recovery are ready. Stop on reset or unstable boot. Compare a targeted fix with clean transitions and normal USB network use, then check return to gadget mode. Require repeated successful handovers, responsive display, both dock hubs, Ethernet and no new teardown errors before closing.

## 2. Track partial enumeration separately

The USB 3 hub appeared without its Ethernet child and USB 2 companion even with Wi-Fi disabled. Capture role, USB tree, port events and driver binding before replug. Distinguish a missing child, a missing driver and a missing network lease. Compare docked boot, in-place charger start and hotplug. The successful boot already had both devices when checked, so the ten-second wait remains unproven.

## 3. Preserve Profile B and check Bluetooth

Stop the ramdisk sync from reinstating the conflicting board bundle for this profile. Preserve unrelated firmware and the rollback copy. Validate a clean install and upgrade with owner-local board data. Check both bands, actual association without Ethernet, keyboard input and wired access across docked and undocked boots. Investigate duplicate module loads separately if Bluetooth fails again.

## 4. Release and subsequent work

Keep the working lab image. Check the release build without lab access services, charging-mode boot, dock reconnect at login and in Plasma, USB storage, optional USB Wi-Fi, recovery and sustained operation. Review firmware licences and privacy, reconcile release notes and select the project licence before the owner tags alpha1.

After dock stability, prioritise Iris hardware video decoding. Establish direct H.264 decode first, then browser acceleration and latency. Keep GPU rendering and video decode results distinct.

## Deferred


- **Why Bluetooth start-up during the parallel Debian boot reset the phone** (avoided by starting BT in the ramdisk). See [timing evidence](https://github.com/Drzet/razr2022_nuc/blob/8d6882976a8f5101d7744a95c1e2a2e6c944f98a/docs/native-status.md).
- **Rare USB-C stall** after a reboot with the dock attached (avoided by starting Linux in place from charging mode).
- **4-lane DisplayPort** (1440p@144 on a DP input).
- **USB-C → DP adapter** (black picture, AUX dies).
- **Audio** (DP audio needs ADSP AudioReach; USB audio via the dock works).
- **Internal panel, touch, cameras, sensors, volume-up, modem, mDNS, suspend.**
- **Bluetooth address:** a real address only via a local overlay, never committed.
