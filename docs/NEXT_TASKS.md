# Oneli · 25 December 2026

Installed desktop per [cover handoff](handoffs/oneli-cover-display.md) is iris3-cover3, built from da2db12. Preserve its modules and the Iris2 recovery set. No dedicated cold starts.

1. **Camera and cover touch ACCEPTED for the next installed desktop.** [Video session and recovery](https://github.com/Drzet/razr2022_nuc/blob/4cee8974d6f9c2381c9f4d944b02a36132a00e33/docs/notes/oneli-camera-video-session-2026-12-24.md) completed at 18:09 on cover3. Accept the reported /etc/ld.so.cache exception for that package transaction. Preserve the 72d27be1 touch and rear RAW evidence and the 08702ebd video evidence. Main 720p/1080p and ultrawide 720p each recorded 600/600 at 30 fps. No rerun of completed tests. Item 3 has completed its RAM trial.
   - Item 3 supersedes the separate camera desktop build and installation release. Carry forward the accepted results. Item 3 includes rear-camera userspace and releases the outstanding short desktop check once.
   - Defer ultrawide 1080p mode selection and OV50A tuning. Preserve the existing Hi1336 sensor modes. Main colour/exposure, test pattern, rotation, autofocus, app compatibility and long recording remain open. Keep samples private.

2. [Native build](handoffs/oneli-native-build.md) — keep sustained builds on hold. The 18% observation was 43 minutes after completion. Confirm the updated capacity records, recovery and telemetry before a new release. The prior owner release applied to the historical workload only. No active charging changes.

3. **RELEASED · frozen in1 installation preparation and one pre-installation rear-camera RAM check.** [Owner freeze and second RAM session](https://github.com/Drzet/razr2022_nuc/blob/c053ed84972cfddf6c988906d8d311f7858f3f93/docs/handoffs/oneli-inner-touch.md) at `claude/inner-touch` `c053ed84972cfddf6c988906d8d311f7858f3f93`. Inner Touch may prepare a separate installer and rollback for exactly the retained `iris3-cover3-camera3-in1` set built from `aff3d0f7`. Keep the frozen commit intact. No rebuild, repacking, repeat qualification runs, flashing or permanent changes under this release. Reversible staging for the single camera check is authorised.
   - Accept inner SDDM keyboard focus and upright picture, scale 2, cover off with cover input inhibited, taskbar and window fitting, and screen keyboard. Record unresolved transient docked touch I2C timeout, first-attempt panel failure on one of two boots (retry succeeded), both backlight service failures and one Plasma crash. No hinge or folded-use support. Do not mask failures.
   - On cat5 verify the original SHA-256 manifest against the image, matching module archive and ID. Record release, source and full digests. Stop on missing or inconsistent evidence. Do not invoke build-image to regenerate it. Save the private KDE/SDDM freeze before leaving RAM if still active. Verify the actual archive contents for user and greeter, including panel, KWin, keyboard and login settings. Preserve separate cover3 settings. The second return to cover3 is not confirmed by the freeze note.
   - Prepare reversible deployment of frozen oneli-screens, fit-inner, fit-windows.js as a persistent KWin script, login-keyboard, saved settings, maliit-keyboard and qtwayland5. Adapt installer and recovery checks for both connector layouts. No fingerprint authentication or other experiments.
   - **Both rear cameras are part of the installed desktop plan.** Adapt [camera-desktop](https://github.com/Drzet/razr2022_nuc/tree/c053ed84972cfddf6c988906d8d311f7858f3f93/tools/native-shell/optional/camera-desktop) and tools/oneli-camera/oneli-camera-setup to in1. Use ARM64 artifact 17563782590 from run 51096385088, verify ZIP SHA-256 `be391b18344b2413ae0a7b4014c6f55da541be3e877a26718e01723cade307ad` and package manifest. Include libcamera0.4, libcamera-ipa, libcamera-tools, libcamera-v4l2, gstreamer1.0-libcamera, Debian libspa-0.2-libcamera and the check dependencies. Apply the desktop user's uaccess rule for media, V4L subdevices and udmabuf in /etc/udev/rules.d/60-oneli-camera.rules and `softdep qcom_camss pre: videocc_sm8450 qcom_iris` in /etc/modprobe.d/oneli-camera.conf. Preserve unrelated rules and fingerprint restrictions. No rear-camera blacklist. Inner camera stays parked.
   - Before staging, save package versions, install marks, config and rules (including absence), and cache originals for offline rollback. Verify reversible changes to the tested set only. On failure or return to cover3, restore previous package and rule state, reload udev, remove trial-only changes and verify recovery. Preserve private evidence and the frozen settings. Bind the check to the original in1 image, module hashes and boot ID. Replace touch4-specific checks and account for inner DSI-1 and cover DSI-2. Do not invoke the separate build or desktop keep.
   - **One owner-run short camera check before installation**, on the verified in1 RAM boot, reusing it if still active or starting the same image once if needed. Keep boot_a on cover3. Run the adapted trial desktop sequence on direct cat5 USB. Verify normal desktop-user access to both rear cameras, no inner camera and Iris at /dev/video0. Check idle power before and after. Six immediate OV50A starts alternating 720p and 1080p with valid frames, sensor still powered for at least three of five reopens, then one Hi1336 capture. Verify both sensors, lenses and camera supplies power down when idle, including lens open/move/release behaviour. Retain battery monitoring (both below 40 °C to start, stop at 45 °C), stop on lost telemetry, new bus/lens/display faults or health regression. Save logs and result privately. No repeat video benchmarks. A PASS goes to installer review only.
   - Prepare verified cover3 recovery including image, modules, settings, services and package state, usable if graphical login fails. Preserve Iris2 recovery. Deliver offline verification, manifest, preflight and rollback instructions for review before installation.

4. **Fingerprint desktop functional PASS accepted.** [Owner-authorised fp3 trial at 22:12](https://github.com/Drzet/razr2022_nuc/blob/e569d239902cfb7234ce9c50f21ded3c1fce7db6/docs/handoffs/oneli-fingerprint.md) supersedes the earlier sensor-info task. The handoff reports three fingers saved in KDE, 4/5 enrolled touches recognised and 0/5 unenrolled touches accepted with second-image retry. Use the final any-finger protocol only. No repeat of this trial. No release for login, unlock, sudo, passkeys or permanent fingerprint installation. Retain the private desktop state and exclude the early RAM enrolment database. Confirm fp-desktop back and cover3 recovery before the next handset session. The PASS alone does not document cleanup.
   - Inner Touch integration at c65c6005: import only tools/fingerprint from `e569d239902cfb7234ce9c50f21ded3c1fce7db6`. Use all six patches and the matching configuration. Update both fp2 references in inner-touch/options.sh to fp3, retaining the final in1 suffix. Update the exact optional patch count in inner-touch/build-image and handoff from 45 to 48. Verify applied list, release and required modules before the trial. Keep sensor inactive for the display/touch session. Verify SDDM keyboard focus on the screen in use with both internal panels present. Do not record password input. This review does not expand hardware authorisation.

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
