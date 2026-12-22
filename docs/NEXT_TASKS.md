# Oneli · 22 December 2026 · cold-start investigation

**Astra coordinates. Claude owns the offline preparation below.** The owner relays this queue pin, builds images and runs handset tests. The [shared order in section 6](notes/reset-loop-review-2026-12-22.md#6-coordinator-follow-up--astra--22-december-2026) governs all agents. It supersedes the earlier orders, including section 8 of the [ports review at 217f186](https://github.com/Drzet/razr2022_nuc/blob/217f186/docs/notes/sm8475-ports-review-2026-12-22.md). Keep the dock transition investigation separate.

## Claude · one offline delivery

Start a dedicated Claude branch from this relayed PR #23 head. Check newer native-shell work before editing. Preserve the default build and existing delay variant. Limit changes to the offline tools, optional patch and handoff under `tools/native-shell/` and `docs/handoffs/`. No handset access, flashing, automatic reboot, deployment or changes to live services.

1. **Evidence.** Reuse or extend existing tools to read saved journal JSON and ramdisk logs by boot ID. Report kernel source time separately from receipt time, label missing clocks and truncated logs, and distinguish replay from repeated setup. Include handoff, clock binding, PCIe, Bluetooth, Servreg, watchdog and recovery events. Provide single-line read-only owner collection commands for missing evidence, RPMh state, bound drivers, panic setting and build identity. Keep raw data private. Check the parser on available exports or small fixtures, including missing timestamps and mixed boot IDs. Label fixtures explicitly.
2. **Cold controls.** Pin e929714, kernel, config, module list and actual ramdisk load order where available. Verify how to exclude CAMCC and VIDEOCC before first load, prove both absent and restore them. Check the existing c9dbaf6 pause against this baseline, including its location and markers. Document independent PCIe sequencing and late Bluetooth controls, proof each took effect, rollback and alternate input if the keyboard is unavailable. Flag any control that needs a ramdisk change. Provide an owner run sheet with first-attempt outcome, retries, dock and power state, timestamps, stop rules and recovery reference. No new image needed for the review.
3. **Conditional work, source only.** Map S10B, S11B, S12B, S1C and S2E consumers, constraints, enable order relative to GPIO80 and patch 0008, and unresolved physical timing. Check retained final config and Gunyah registration prerequisites, marking missing evidence unknown. No rail or watchdog variant until the section 6 criteria are met and Astra reviews the evidence.
4. **Audio, offline only.** Follow the [updated audio handoff](handoffs/oneli-adsp-audio-race.md). Prepare a separately selectable PDR acknowledgement patch and verify it against the actual audio stack. Leave recovery enabled. No audio hardware trial during cold isolation.

Return one linked handoff with commit IDs, changed paths, exact commands, actual check results, owner steps, rollback and unresolved evidence. Distinguish source findings, [INFERRED] hypotheses and hardware observations. Report once on completion or a concrete blocker after finishing independent work.

---

## Historical queue · 20 December 2026 · dock reliability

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
