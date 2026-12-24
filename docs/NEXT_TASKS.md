# Oneli · 24 December 2026

Installed desktop per [cover handoff](handoffs/oneli-cover-display.md) is iris3-cover3, built from da2db12. Preserve its modules and the Iris2 recovery set. No dedicated cold starts.

1. **RELEASED · one cat5 build and one owner-run cover3 RAM trial including bounded libcamera video.** Camera and Touch may integrate and proceed on `claude/touch-gpi-ring` from [43f85b6e](https://github.com/Drzet/razr2022_nuc/blob/43f85b6e003f7f8f244bd57f364d3de048f1b9c0/docs/notes/oneli-camera-touch2-session-2026-12-24.md) without another release within this scope. This supersedes the step 5 hold only for this session.
   - Accept 72d27be1 for touch, rear RAW capture and clean recovery. No recurrent touch bus faults or AK7377 resume errors were reported. The 40/40 Hi1336 result used a manual zero delay. It is evidence for the change, not validation of the new patch. Keep the original artifacts, logs and private results.
   - Append `0002-hi1336-power-off-after-stream.patch` after the 49 existing patches in the combined recipe. Retain the GPI and AK7377 fixes. Update release, comparator, session and output paths together. Record the exact source, applied patches and hashes. Require build-both PASS, fresh installed health and verified rollback. No manual power overrides. Keep inner disabled, BOB at 3.320 V and stabiliser off.
   - **Owner decision · no repeat tests.** Carry forward the accepted touch and rear RAW results from 72d27be1. Skip the touch, dock, wake, RAW, pattern, rapid-start, focus and decoder test suites. On direct cat5 USB go from verified RAM boot to rear sensor activation and libcamera. Adapt the session and video entry points to use the two previously qualified rear sensors directly, without requiring this boot's touch or RAW trial records. Do not fabricate PASS records. Observe Hi1336 startup during the new libcamera captures. Keep identity, health, power, telemetry and rollback checks.
   - Integrate camera runbook step 5 before session back. Verify ARM64 artifact 17563782590 against SHA-256 be391b18344b2413ae0a7b4014c6f55da541be3e877a26718e01723cade307ad and preserve package rollback. Test ultrawide then main once each at 720p, then one successful rear camera at 1080p. Per mode check eight content frames, then request 600 frames (20 s target). Require all frames and at least 29 fps for PASS. Record per-mode status, measured fps, CPU, errors, battery peaks and sample quality. Keep images private.
   - Both batteries below 40 °C before video. Monitor both logs during captures. Stop at 45 °C on either pack, lost telemetry, unexpected flip charging, excessive heat, new bus/display fault, health regression, hang or restart. On completion or early stop use session back. Verify boot_a unchanged, installed cover3, network, services, packages, configuration and module cleanup. Report any exceptions. No flashing, permanent install, inner camera work, long streaming, browser tests or native compile.
2. [Native build](handoffs/oneli-native-build.md) — keep sustained builds on hold. The 18% observation was 43 minutes after completion. Confirm the updated capacity records, recovery and telemetry before a new release. The prior owner release applied to the historical workload only. No active charging changes.

3. **Inner panel · RELEASED separately for one cat5 build and one owner-run RAM diagnostic after item 1 returns to verified cover3.** Use [the inner display handoff](https://github.com/Drzet/razr2022_nuc/blob/d6a856ea0b7936e8460ecc247dcb88edd109d82c/docs/handoffs/oneli-inner-display.md) at `claude/inner-display` `d6a856ea0b7936e8460ecc247dcb88edd109d82c`. The camera/video assignment and its image stay unchanged. A disposable build copy may be prepared while waiting, once the cat5 source tree is idle.
   - Use build-ramboot in its separate work directory. Retain build.log and inner-set.json and verify the image hash against the manifest. Fastboot RAM boot only, phone unfolded, no dock. Keep the Debian isolation and automatic return timer. No flash, desktop integration, touch or fold changes.
   - Before this run make inner-run exit if the manual start marker times out. The pinned script currently logs the timeout and continues. This narrow correction is authorised. Record the resulting SHA. Stop on missing modules or failed display bring-up. No speculative changes to rails or GPIO order.
   - Record the first picture separately from the picture after off/on. Check brightness, all three DSC tables and both screens in both orders. Save inner-report, /run/inner.log and kernel messages to cat5 before reboot. Record visual quality and display faults separately even on script PASS. Verify return to cover3. Desktop integration requires review of connector mapping and shared DPU changes.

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
