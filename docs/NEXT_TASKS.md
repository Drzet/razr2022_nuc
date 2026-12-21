# Oneli · 21 December 2026 · dock reliability and video preparation

Astra coordinates. The [Wi-Fi investigation](WIFI_REVIEW_2026-12-20.md) is closed at lab scope. Both Sol Wi-Fi assignments are closed. Preserve the [previous assignments](https://github.com/Drzet/razr2022_nuc/blob/25b321c2c73e066d77dcf9222ac21f4c0d56de97/docs/NEXT_TASKS.md). The priorities below grant no device access or deployment authority. The owner runs hardware tests.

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

## Video acceleration proposal

Astra proposes two parallel offline tasks while Claude investigates cold-boot resets outside the dock. The reset cause remains open. [PR #21](https://github.com/Drzet/razr2022_nuc/pull/21) covers ramdisk error handling. Keep reset work separate from decoder changes. Dock stability remains an alpha1 priority.

**Ready for owner relay.** Each assignment starts on receipt of its own relay. Both branches start at `4e3f699b00348aa0357b84bcd2067dffb0230156` in Drzet/razr2022_nuc. Read coordination docs at the relay SHA, not the work branch. Preserve the installed desktop and existing shared DTS restrictions. Start from the [21 December handset findings](STATUS.md) and [shared build baseline](COORDINATOR_HANDOVER.md#shared-video-build). Read **Hardware video decode (iris)** in [Claude’s engineering notes](https://github.com/Drzet/razr2022_nuc/blob/4e3f699b00348aa0357b84bcd2067dffb0230156/docs/native-status.md) before implementation.

### Delivery rules

- Sol 1 owns `sol/oneli-iris` and paths `tools/native-shell/patches/iris/`, `tools/native-shell/iris/` and `docs/handoffs/oneli-iris.md`.
- Sol 2 owns `sol/oneli-video-userspace` and paths `tools/oneli-video/` and `docs/handoffs/oneli-video-userspace.md`.
- Work in parallel. Use existing build hooks, with one optional scoped workflow per task if needed (`.github/workflows/oneli-iris.yml` or `.github/workflows/oneli-video-userspace.yml` respectively). No full image build or deployment. No writes to Claude’s branch. Check his latest head for integration conflicts before delivery.
- Share the standard stateful V4L2 interface. Discover decoder nodes by capabilities and formats. Do not assume a video node number. Deliver one verified branch commit reference, handoff, artifact digests where produced and a concise owner test entry point. Report hardware-only checks as pending.

### Assignments

- **Sol 1 — Iris decoder.** Reconcile the [October driver work](history/COORDINATOR_VPU_REVIEW_2026-10-18.md) with the patched kernel and the [Zenfone 9 Iris report](https://kernelthread.org/t/20261213202621.158194-1-dev%40farias.me). Check the SM8450-compatible platform data derived from Milos against Oneli resources. Identify the fix for premature end-of-stream in diting r38 or later and check whether it applies to our tree. Prepare an isolated decode-only candidate with board resources, driver matching, firmware lookup and module staging. Document exact build inputs, compile results, remaining hardware checks and rollback. Reuse the [owner-local firmware](../firmware/README.md). Leave encoding disabled.
- **Sol 2 — Playback.** Prepare a reproducible Debian arm64 test kit for direct V4L2 H.264 decode and a CPU reference. Review [diting’s VA-API bridge](https://github.com/royka1/diting-ubuntu/tree/main/ubuntu-diting/packages/libva-v4l2-stateful) for browser playback. Target 8-bit NV12 first. Check the `msm_drv_video.so` alias, actual Firefox and Vivaldi decode paths and premature end-of-stream. Leave 10-bit and AV1 out of this milestone. Include device selection, frame verification, dropped frames, CPU use, software fallback detection and a later Moonlight latency check. Work independently of kernel delivery.

The first owner-run milestone is verified 1080p60 H.264 output from Iris. Confirm driver binding, firmware initialization, correct frames and clean drain/restart. Then check 8-bit HEVC and VP9, browser VA-API playback and streaming latency. Vulkan enumeration, smooth software playback and advertised profiles alone cannot establish hardware decoding.

## Deferred


- **Why Bluetooth start-up during the parallel Debian boot reset the phone** (avoided by starting BT in the ramdisk). See [timing evidence](https://github.com/Drzet/razr2022_nuc/blob/8d6882976a8f5101d7744a95c1e2a2e6c944f98a/docs/native-status.md).
- **Rare USB-C stall** after a reboot with the dock attached (avoided by starting Linux in place from charging mode).
- **4-lane DisplayPort** (1440p@144 on a DP input).
- **USB-C → DP adapter** (black picture, AUX dies).
- **Audio** (DP audio needs ADSP AudioReach; USB audio via the dock works).
- **Internal panel, touch, cameras, sensors, volume-up, modem, mDNS, suspend.**
- **Bluetooth address:** a real address only via a local overlay, never committed.
