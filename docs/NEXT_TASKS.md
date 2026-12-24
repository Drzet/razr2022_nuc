# Oneli · 24 December 2026

Installed desktop per [cover handoff](handoffs/oneli-cover-display.md) is iris3-cover3, built from da2db12. Preserve its modules and the Iris2 recovery set. No dedicated cold starts.

1. **RELEASED · one cat5 build and one owner-run combined Camera + Touch RAM session.** Use [the combined handoff](https://github.com/Drzet/razr2022_nuc/blob/58ef11899a64b30620e308e67058fad09157d50d/docs/handoffs/oneli-camera-touch.md) and `tools/native-shell/optional/camera-touch` on `claude/camera-touch` at `58ef11899a64b30620e308e67058fad09157d50d`. This replaces the standalone Touch2 trial at e9625969 and the separate first camera trial.
   - Preserve the verified cover2 image eded5664 and 408 modules. Use the disposable cat5 kernel checkout for `build-both` because it cleans untracked files. Proceed only on PASS with verified cover3 rollback. Run `session prepare` then `session boot`. Keep boot_a and cover3 modules intact. No flashing or permanent installation.
   - **24 December · RAW camera phase RELEASED for the current uninterrupted RAM boot of 8074bdac only.** This overrides the touch PASS prerequisite for this boot. Retain the [original FAULT and evidence](https://github.com/Drzet/razr2022_nuc/blob/30c76cec/docs/notes/oneli-touch-session-2026-12-24.md). Four touch I2C errors and one recovered cover timeout preceded camera activation. The second dock tap remains untested. The DMA diagnosis still needs log confirmation.
   - Preserve the touch record and kernel log before camera activation. With the dock removed, cover working and cat5 USB restored, avoid touch input and proceed directly to `session camera` under the limits below. Do not resave the baseline or bypass any check. On a new fault, regression, restart or failed check stop and use `session back`. For future trials require touch PASS and both displays working. No installation or touch acceptance.
   - On cat5 USB only, run `session camera` for the three raw sensor tests. Both batteries must be below 40 °C at start. Keep BOB at 3.320 V and stabiliser off. Stop at 45 °C on either pack, lost telemetry, fault, regression or unexpected restart. No libcamera step 5 or sustained video.
   - After testing or an early stop with the phone reachable, run `session back`. Confirm installed cover3, unchanged boot_a, health, decoder and cleanup. Keep results private and report each sensor separately. If the combined image fails to boot, recover and verify cover3 first. Only then may the owner use the [Touch2-only fallback](https://github.com/Drzet/razr2022_nuc/blob/be2d00265b243a6c1311408f6facb5b82f2155ef/docs/handoffs/oneli-cover-touch.md) at be2d0026 to isolate the failure.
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
