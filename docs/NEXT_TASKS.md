# Oneli · 24 December 2026

Installed desktop per [cover handoff](handoffs/oneli-cover-display.md) is iris3-cover3, built from da2db12. Preserve its modules and the Iris2 recovery set. No dedicated cold starts.

1. **RELEASED · one revised cat5 build and one owner-run Camera + Touch RAM session on cover3.** This replaces the completed 8074bdac session. Touch and Camera may integrate and proceed on `claude/touch-gpi-ring` from [20a9e84](https://github.com/Drzet/razr2022_nuc/blob/20a9e840381be10110f5f8294cb45dda42730fa1/docs/notes/oneli-camera-session-2026-12-24.md) within the scope below. No second release needed for these changes. Do not run the unchanged recipe at that pin.
   - Keep image 8074bdac, its matching modules, logs and private results separate. Both rear sensors produced real RAW pictures. Inner OV32C4C is parked by owner decision. The touch verdict remains FAULT. The previous one-boot exception expired. Cover3 boot_a and decoder were verified on return. Wi-Fi/onl and CUPS differences were accepted manually, not a clean comparison.
   - Integrate both supplied patches in the combined options only, after the existing patches. Require the build log to show both GPI I2C descriptor retirement and the AK7377 wake delay. Use a distinct release, module directory, set and results path. Update build, comparator and session pins together. Keep the existing camera and touch configuration. Skip inner driver activation, probing and captures in the session. Record the final source SHA and artifact hashes. Build once on cat5 in the disposable kernel tree. Require build-both PASS and verified cover3 rollback before boot.
   - Start from fresh cover3 health and network records. Verify boot_a and use RAM boot only. With cameras blocked check both battery logs, especially fresh flip gauge readings. Record the kernel log from boot. Exercise repeated taps across multiple DMA ring cycles, screen timeout, double-tap wake, and two monitor connections with a recorded tap and both displays working each time. Require touch PASS and no ring exhaustion, prep_slave_sg failure, missing touch, frame timeout or link reset before camera activation.
   - Direct cat5 USB only for RAW. Check the shared DMA change against camera regulator access and continued flip telemetry. Keep BOB at 3.320 V and stabiliser off. Main OV50A real picture first, then pattern, repeat and focus sweep. Count AK7375 resume errors against the previous 39. Ultrawide Hi1336 repeated starts with fixed focus first, then comparable starts with lens movement. Record frames, timeouts and focus results separately. A failed pattern or isolated no-frame result is evidence, not a sensor-wide verdict.
   - Require both packs below 40 °C at camera start. Stop at 45 °C on either pack, missing telemetry, new bus or display fault, regression, hang or restart. Use session back after completion or early stop. Verify unchanged boot_a, cover3, decoder, health, connectivity and cleanup. Retain comparison evidence and explicitly report any exceptions. No flashing, permanent install, inner investigation, libcamera or sustained video.
2. [Native build](handoffs/oneli-native-build.md) — keep sustained builds on hold. The 18% observation was 43 minutes after completion. Confirm the updated capacity records, recovery and telemetry before a new release. The prior owner release applied to the historical workload only. No active charging changes.

Owner controls relay, merges and hardware. Other camera and fingerprint work retains its existing pins.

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
