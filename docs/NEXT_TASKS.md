# Oneli · 24 December 2026

Installed desktop per [cover handoff](handoffs/oneli-cover-display.md) is iris3-cover3, built from da2db12. Preserve its modules and the Iris2 recovery set. No dedicated cold starts.

1. **Camera and cover touch ACCEPTED for the next installed desktop.** [Video session and recovery](https://github.com/Drzet/razr2022_nuc/blob/4cee8974d6f9c2381c9f4d944b02a36132a00e33/docs/notes/oneli-camera-video-session-2026-12-24.md) completed at 18:09 on cover3. Accept the reported /etc/ld.so.cache exception for that package transaction. Preserve the 72d27be1 touch and rear RAW evidence and the 08702ebd video evidence. Main 720p/1080p and ultrawide 720p each recorded 600/600 at 30 fps. No rerun of completed tests. Item 3 may proceed now.
   - Camera/Touch agent on `claude/touch-gpi-ring` from 4cee897 may prepare the desktop recipe, installer and rollback now. Keep cover3 installed until items 3 and 4 have finished and returned to cover3, or the coordinator has explicitly moved them off that baseline. Do not compete for cat5 or the handset. No changes to the active trial images.
   - One cat5 desktop build after the queue clears. Retain the tested cover3, GPI, touch, AK7377 and Hi1336 changes. Include OV50A 0003 in a distinct release with matched modules. Keep the inner camera disabled and unprobed. No inner panel, fingerprint or voltage changes. Use the verified ARM64 libcamera package set from the video trial, reversible package changes and normal desktop-user access. Ensure rear sensors are available without the lab scripts and idle when unused. Do not leave the test blacklist blocking the rear cameras.
   - **Conditional owner installation release.** First RAM-boot that exact candidate. Check only new behaviour: immediate main-camera reopen and 720p/1080p mode switch within the powered interval, without the two-second workaround, plus desktop-user camera access and idle power-down. Require actual frames and no new bus, lens, display or service errors. Preserve battery safeguards, live telemetry and health checks. Stop on a fault or failed recovery. Preserve a verified cover3 image, matching modules, package rollback and separate Iris2 recovery. Record source and hashes. After PASS the owner may install that same set on A, verify boot image, release, module identity, desktop health and package state, then publish the new installed baseline. Do not install 08702ebd directly or use the old Iris2-targeted rollback as the primary recovery.
   - Defer ultrawide 1080p mode selection and OV50A tuning. Preserve the existing Hi1336 sensor modes. Main colour/exposure, test pattern, rotation, autofocus, app compatibility and long recording remain open. Keep samples private.

2. [Native build](handoffs/oneli-native-build.md) — keep sustained builds on hold. The 18% observation was 43 minutes after completion. Confirm the updated capacity records, recovery and telemetry before a new release. The prior owner release applied to the historical workload only. No active charging changes.

3. **RELEASED · inner display desktop candidate.** Inner agent may implement the desktop recipe and session on `claude/inner-display` from [425e551](https://github.com/Drzet/razr2022_nuc/blob/425e551c292d43d0d915dc0edec896d342aebe1a/docs/handoffs/oneli-inner-display.md), build once on cat5 and proceed to one owner-run desktop RAM boot. No further release needed within this scope. This replaces the completed small diagnostics. No third diagnostic or repeat pattern, brightness or DSC sweeps.
   - Use installed iris3-cover3 plus inner patches 0001–0005, including revised 0004 (table 1, 120 ms first-start wait and one retry) and the MDSS fix. Keep the normal Debian desktop, GPU, Iris, battery monitoring and dock support. No cameras, fingerprint, new touch or fold integration. Leave default builds and installed cover3 unchanged.
   - Use a distinct release and matching temporary modules. Verify the installed cover3 image, modules and rollback set before trial. Record source, hashes, preflight network, failed services including smartmontools, both battery logs and KDE display state. Adapt candidate connector checks and cover-wake to identify the actual panels (expected inner DSI-1, cover DSI-2). Keep single-panel cover3 behaviour intact and preserve the owner's display settings.
   - With cat5 and handset free, boot from RAM only, unfolded, initially on cat5 USB. Capture the first panel response before any userspace display cycle. Record first-attempt success versus recovery by retry, final 0x9c and visible picture. The driver can return success even after two missing replies. Confirm KDE login, correct internal outputs, normal refresh and external monitor coexistence on the dock. Record any clock, TE, timeout, underrun or link faults. Keep unfolded throughout. Stop on persistent black screen, regression, instability or lost monitoring.
   - Retain logs privately. Return to cover3, verify unchanged boot_a, installed module set, desktop layout, services and monitoring, and remove trial-only modules. No flashing or permanent installation. Serialize with fingerprint. If fingerprint is already active, let it finish first. Both trials retain cover3 as their baseline.

4. **Fingerprint · conditional release for one isolated cat5 build and one owner-run RAM sensor-info session.** Fingerprint agent on `claude/oneli-fingerprint`, [reviewed handoff](https://github.com/Drzet/razr2022_nuc/blob/d66ff1e0bc322bd297773d4ef2a2574c6eef9f26/docs/handoffs/oneli-fingerprint.md) at `d66ff1e0bc322bd297773d4ef2a2574c6eef9f26`. Correct the following before packaging. No boot of unmodified d66ff1e.
   - In fp-run distinguish an explicit unsupported route or clean refusal from a generic probe failure. Never fall back after an ambiguous result, crash, timeout, kernel fault or unsuccessful unload. Confirm the first driver is absent before switching. If the distinction is unavailable, stop. Recheck safety immediately before powering the sensor. In fp-session bind fp-set.json to the checked-out source commit and image hash. Report failed-service changes against preflight on return. Verify these paths offline and publish the exact corrected SHA and first command pinned to it. These scoped changes need no further release.
   - After the camera and inner-display sessions return to verified cover3, with no other build or trial active, use a separate worktree and output directory. Require build PASS and fp-session check before boot. Idle phone, direct cat5 USB, no dock or cameras. Preserve boot_a and the existing recovery set. No flash.
   - Verify nine firmware hashes read-only, TA build info with sensor off, then one sensor-info attempt only. BOB unchanged at 3.320 V, L9C requested at 3.304 V, verify off afterwards. Keep the documented thermal limits. Stop on first sensor failure, unexpected power state, fault or restart. Return via fp-session back and verify cover3, both pack readings and service state. Keep OTP and raw logs private. No capture, enrolment, RPMB, authentication changes or desktop installation.

Owner controls relay, merges and hardware. Other camera work retains its existing pins.

<details>
<summary>23 December queue and older history</summary>

# Oneli · 23 December 2026

**Owner priority: working flip battery monitoring before any further sustained load.** Last installed desktop reported: Iris2 2ccb7fe8. Preserve its modules. PID 1 guard merged in #27. No dedicated cold starts.

1. On owner relay, Thermal leads **one** optional Iris2 + T + P candidate. P supplies bus patch 0001, CONFIG_I2C_CHARDEV=y, oneli-packs, oneli-flip-watch and service. Verify the combined configuration and warning delivery. Keep the default build unchanged.
2. Validate fresh readings from both packs, board sensors and actual clocks during idle and ordinary use. No sustained playback, streaming matrix or benchmarks until reviewed. No active control changes.
3. Camera and fingerprint need updated recovery against the installed desktop. Dock and GPU investigation stays passive. See [23 December decisions and all 35 branch tips](INTEGRATION-2026-12-23.md) for acceptance criteria, PR order and remaining assignments. Owner controls relay, merge and hardware.

<details>
<summary>22 December queue, superseded by the instructions above</summary>

# Oneli · 22 December · after the six cold starts

**No further dedicated cold starts.** The working desktop is now image 2ccb7fe8 (Iris, PID 1 guard included) with its matching modules. The [PID 1 evidence](notes/init-handoff-race-2026-12-22.md) supports the guard at provisional scope. Wi-Fi state was unrecorded. Use Profile B during ordinary use and preserve logs only if a fault recurs. Do not treat a later dock, Wi-Fi or audio failure as the same event without timing evidence. Previous clock and pause controls stay available, inactive.

## Current assignments

Use the full [package requirements](ASSIGNMENTS.md) at the owner-relayed SHA. Each assignment starts on relay. No automatic dispatch, extra hardware sessions or changes to the default build. Create the listed branch from that pin. One complete handoff per package.

| Agent | Package and branch | First priority |
|---|---|---|
| Fingerprint Opus → P | claude/pack-telemetry | Give a written L9C/BOB decision for fingerprint step 3 and assess shared camera loads. Complete dual-pack telemetry. No voltage changes. |
| Thermal Opus → T | claude/thermal | Map sensors and deliver the read-only monitor before sustained load. |
| GPU Opus → G | claude/gmu | Isolate GMU/HFI fixes and identify the hardware renderer. No stress testing. |
| USB Opus → U | claude/dock-reliability | Prioritize gadget teardown, then separate hub and direct DP failures. |
| Release Opus → R | claude/release-audit | Verify the producer fallback, tag coverage and recovery. Reuse the archived ZIP and [PR 25](https://github.com/Drzet/razr2022_nuc/pull/25). No duplicate trigger work. |
| Camera Opus | Existing claude/oneli-camera | Finish CI, matched build and rollback runbook. The older init already checks getpid in main. Check the actual handler guard or the qualified init blob c14c1cfdd154bc03296529b94996ffa033cdae48. Require a negative test against b4e0fc0531. |
| Tester Opus | Stand down from dedicated reboot tests | Preserve Wi-Fi uncertainty in the record. No additional reboot series. |

## Review and next hardware milestone

- [Fingerprint runbook PR 26](https://github.com/Drzet/razr2022_nuc/pull/26) covers the pinned five-patch rebuild. Hosted checks passed. No sensor power before P. Preserve the full lab build requirement.
- Camera has no handset acceptance. Do not use the older newest-file instructions. [Camera tools run 51115098980](https://github.com/Drzet/razr2022_nuc/actions/runs/51115098980) failed the ARM64 refusal check. Review the superseding delivery before release.
- [Iris](handoffs/oneli-iris.md) H.264 and HEVC 8-bit decode are accepted on the handset. Next owner session: the prepared 1080p60 streaming run with Lynx, `tools/oneli-video/qualify-stream`. Three short optional checks are in the [follow-up note](notes/iris-followups-2026-12-22.md). No combined camera, fingerprint or audio build. No sustained playback before T. No trial is authorized by this queue alone.
- D and A remain available for later relay. S stays deferred. Preserve the [previous queue](https://github.com/Drzet/razr2022_nuc/blob/b4e0fc0531fbc3286e854f7bda5f637333eebe6d/docs/NEXT_TASKS.md).


</details>

</details>
