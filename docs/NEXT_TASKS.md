# Oneli · 25 December 2026

The rotation installer reports in1 running at deployment. Item 5 covers rotation only. Preserve [iris3-cover3](handoffs/oneli-cover-display.md) and its modules and the Iris2 recovery set. No dedicated cold starts.

1. **Camera and cover touch ACCEPTED for the next installed desktop.** [Video session and recovery](https://github.com/Drzet/razr2022_nuc/blob/4cee8974d6f9c2381c9f4d944b02a36132a00e33/docs/notes/oneli-camera-video-session-2026-12-24.md) completed at 18:09 on cover3. Accept the reported /etc/ld.so.cache exception for that package transaction. Preserve the 72d27be1 touch and rear RAW evidence and the 08702ebd video evidence. Main 720p/1080p and ultrawide 720p each recorded 600/600 at 30 fps. No rerun of completed tests. Item 3 has completed its RAM trial.
   - Item 3 supersedes the separate camera desktop build and installation release. Carry forward the accepted results. Item 3 includes rear-camera userspace and records the completed short desktop check.
   - Defer ultrawide 1080p mode selection and OV50A tuning. Preserve the existing Hi1336 sensor modes. Main colour/exposure, test pattern, rotation, autofocus, app compatibility and long recording remain open. Keep samples private.

2. [Native build](handoffs/oneli-native-build.md) — keep sustained builds on hold. The 18% observation was 43 minutes after completion. Confirm the updated capacity records, recovery and telemetry before a new release. The prior owner release applied to the historical workload only. No active charging changes.

3. **RELEASED · one owner installation of frozen in1 on boot_a.** [Reviewed handoff](https://github.com/Drzet/razr2022_nuc/blob/6cf008ad2dfd10e86bfa64296f5de630032a59d3/docs/handoffs/oneli-inner-touch.md) on `claude/inner-touch` at `6cf008ad2dfd10e86bfa64296f5de630032a59d3`. The only change since the owner-reported installer check PASS at `17955b99` is documentation. Accept the single RAM camera PASS (six alternating main 720p/1080p starts, 5/5 warm reopens, ultrawide, idle and lens power-down, desktop access and Iris). No repeated qualification, rebuild, repack or separate camera install.
   - From the running tested RAM session on direct cat5 USB use [desktop-install](https://github.com/Drzet/razr2022_nuc/blob/6cf008ad2dfd10e86bfa64296f5de630032a59d3/tools/native-shell/optional/inner-touch/desktop-install) `go` once. Before confirming, match the saved camera check.pass boot ID to the running boot and compare the private manifest with the handoff for `iris3-cover3-camera3-in1` from `aff3d0f7`. SHA-256 image `91238e9e61c3ac9a7841e728d098b497e4ba4ac7cda3c23ea9b5c8dc01da4ca9`, modules `b7e0f1b4eb9b66a8e797d4bcdbb0822fee1e72f99d1babb405027988d0913b42`, ID `d88b45fa005874b085b82e31fa82c06c9ec1b1ba73d12a2032f034770d3519d9`. Verify the private freeze includes user and SDDM layouts, panel, Plasma, KWin and login keyboard settings. Keep the original freeze and separate cover3 backup.
   - Only Oneli connected for fastboot. Confirm both packs individually above 25% and below 40 °C with working monitoring before proceeding. Stop before writing on any mismatch, missing evidence or fault. Preserve cover3 image and modules and Iris2 recovery. No other partition writes.
   - Keep oneli-screens, fit-inner, login-keyboard, maliit-keyboard, qtwayland5 and frozen settings. Install fit-windows.js persistently. Retain both rear cameras with staged libcamera packages, desktop uaccess rule and Iris-first CAMSS softdep. Inner camera parked, fingerprint restrictions unchanged. Open phone only. Track the recovered touch I2C timeout, panel retry, backlight failures and Plasma crash.
   - Verify installed image readback, release and modules, upright inner touch login, cover off and inhibited, KWin script, camera presence and idle, Iris, monitoring and health logs. Report result and any differences. A failed check after writing can leave in1 installed. On failed flash, boot, login or functional regression use `desktop-install back` via cat5 (fastboot if needed). Verify cover3 boot, modules, settings, login, services, package and rule restoration. Preserve private logs. Installation and rollback have only been simulated so far.

4. **Fingerprint desktop functional PASS accepted.** [Owner-authorised fp3 trial at 22:12](https://github.com/Drzet/razr2022_nuc/blob/e569d239902cfb7234ce9c50f21ded3c1fce7db6/docs/handoffs/oneli-fingerprint.md) supersedes the earlier sensor-info task. The handoff reports three fingers saved in KDE, 4/5 enrolled touches recognised and 0/5 unenrolled touches accepted with second-image retry. Use the final any-finger protocol only. No repeat of this trial. No release for login, unlock, sudo, passkeys or permanent fingerprint installation. Retain the private desktop state and exclude the early RAM enrolment database. Confirm fp-desktop back and cover3 recovery before the next handset session. The PASS alone does not document cleanup.
   - Inner Touch integration at c65c6005: import only tools/fingerprint from `e569d239902cfb7234ce9c50f21ded3c1fce7db6`. Use all six patches and the matching configuration. Update both fp2 references in inner-touch/options.sh to fp3, retaining the final in1 suffix. Update the exact optional patch count in inner-touch/build-image and handoff from 45 to 48. Verify applied list, release and required modules before the trial. Keep sensor inactive for the display/touch session. Verify SDDM keyboard focus on the screen in use with both internal panels present. Do not record password input. This review does not expand hardware authorisation.

5. **Automatic rotation ACCEPTED for continued use on in1.** [Owner result and handoff](https://github.com/Drzet/razr2022_nuc/blob/6713d9610e828a02fbb25637f58cffd8ef2aaf0c/docs/handoffs/oneli-sensors.md) reviewed after installation. Only the handoff changed since [installed code](https://github.com/Drzet/razr2022_nuc/tree/5536d7d726240720820a4bc9cae504340fc27951/tools/sensors/rotation). Owner confirmed correct orientation after the installer restart. Retain oneli-sensors and oneli-orientation. No kernel or boot image change. Keep calibration private. No reinstall, dedicated reboot or repeat trial. Observe docking, screen wake and SLPI stability in normal use. Preserve logs if a fault occurs.
   - **Offline follow-up accepted at [455a53eb](https://github.com/Drzet/razr2022_nuc/blob/455a53eb915223a6484cfd8c206bb122607e551a/docs/handoffs/oneli-sensors.md)** including rotation-button c20fe4e7. Independently checked continuous failed opens (three bounded attempts, never ready), failed service disable (removal failed and state retained), malformed KDE JSON (undo failed and retained note). No deployment. Original KDE and D-Bus state for 5536d7d7 remains unverified. The 12:22 SLPI crash remains unexplained.
   - **Conditional release for one owner-run in1 taskbar rotation lock update when ready.** Sensors and Rotation Button share this merged base. Record final commit, checks and update/rollback paths before owner use. The current widget is a draft. Current rotation-install go omits it and restarts the DSP and phone. Do not use full go/back for this update.
   - Finish the Plasma button and narrow updater. Build the matching oneli-orientation executable and unit together. Reject Lock(true) before a valid direction exists, never persist undefined, and recover unlocked from invalid state. Restrict the new system-wide Lock method to the intended desktop user and root while retaining sensor queries. Keep the icon in sync with actual Locked state including service loss and return. Verify offline on a private bus with a persistent claim, lock, release, service restart, unlock, failed save and unauthorised caller. Check Plasma packaging and taskbar placement.
   - Back up the actual installed binary, unit, any affected policy, lock state and panel configuration. Verify a reversible update and restore on failure. Limit changes to that service, lock policy/state and widget. Leave oneli-sensors, SLPI, sensor files, calibration, KDE rotation defaults and other panel items alone. No boot image, kernel or partition change. Activate together at the next ordinary start if necessary for KWin. No dedicated reboot.
   - One brief owner check of the new function only. Lock a known orientation, turn the phone and confirm the picture stays fixed, unlock and confirm rotation resumes with matching icon. On regression restore prior working rotation and panel. Report the result. No repeat sensor trial.
   - Fold detection stays deferred. GPIO115 ownership by cci1 [INFERRED] needs confirmation. Preserve ultrawide operation. No live pin changes or new build.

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
