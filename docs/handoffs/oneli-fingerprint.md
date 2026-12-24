# Fingerprint · 24 December 2026 · first hardware session released with conditions, corrected

**Status.** One RAM image and one cat5 session script are prepared on the installed `iris3-cover3`. The session checks the firmware, talks to Motorola's trusted application (TA) and asks it once to recognise the sensor. **The first RAM run stopped at the safety check, so the TA and the sensor have not been contacted yet.**

**Release.** [NEXT_TASKS `93061a8c`](https://github.com/Drzet/razr2022_nuc/blob/93061a8c/docs/NEXT_TASKS.md), item 4: one cat5 build and one session, **after the camera and inner display sessions are back on verified cover3** and with no other build or trial active. The required corrections are in **`39f094c862544600d414b9c15160a3799234cf50`**. Only that commit may be built and started, never `d66ff1e`.

**First cat5 build, 24 December, `1492cc1c`:** the kernel was built in 30 minutes, then `check-ramdisk` stopped on a wrong file name in the check itself (`ufs_qcom.ko` instead of `ufs-qcom.ko`). Corrected. The kernel is used again, because its patches, options and shared build files are the same. 

**First RAM run, 24 December, `aa773bd7`:** the image started, battery 30.0 °C, BOB 3.320 V, L9C never used. The safety check then took `kernel.panic_on_rcu_stall=1` in the kernel command line for a fault. **False alarm, no fault was in the log.** Corrected, and a stop now names its line. No TEE driver was loaded and the sensor got no power.

**What a pass proves:** Oneli's own TA answers Linux and accepts the sensor at L9C 3.304 V. **What it does not prove:** touch capture, matching, or the exact part number (section 3).

| | |
|---|---|
| Branch | `claude/oneli-fingerprint`, based on main `92165310` |
| Changed paths | `tools/fingerprint/`, this file. The old CI build workflow is removed, cat5 builds |
| Default build | unchanged. All patches stay optional |
| Not included | capture, enrolment, RPMB, Gatekeeper, PAM, any BOB change |
| Replaces | the 22 December runbook ([old text](https://github.com/Drzet/razr2022_nuc/blob/311a396/docs/handoffs/oneli-fingerprint.md)) and its pins, including PR 26 |

## 1. Session, after release

cat5, phone on cat5 USB, no dock, no camera in use. Not while another agent's build or phone session runs.

```
cd ~/oneli/razr2022_nuc && git fetch -q origin claude/oneli-fingerprint && git worktree add --detach ~/oneli/fp-src 39f094c862544600d414b9c15160a3799234cf50 && ~/oneli/fp-src/tools/fingerprint/ramboot/build-ramboot ~/oneli/fp
```

An optional second argument names a finished kernel folder of another build, which is copied to save time. It stops if another build runs on cat5. It never writes `~/oneli/shell` or `~/oneli/linux-ncm`. Then:

```
~/oneli/fp-src/tools/fingerprint/ramboot/fp-session check
~/oneli/fp-src/tools/fingerprint/ramboot/fp-session boot
~/oneli/fp-src/tools/fingerprint/ramboot/fp-session back
```

The owner restarts the phone holding Volume Down when `boot` asks, and does not touch the power button while the test runs. Everything else is automatic.

| Step in the RAM image | Stops when |
|---|---|
| Safety | battery 42 °C or more, kernel fault, BOB not 3.320 V, L9C already in use |
| Firmware | one of the nine TA files differs from the known hashes, or the partition is writable |
| TA, sensor off | mainline `qcomtee` first. The imported QSEECOM driver only under the rule below |
| Power gate | battery, kernel faults, BOB, L9C off and no camera are checked again right before the sensor gets power |
| Sensor, once | init, OTP read, sleep. L9C must be off afterwards |
| Cleanup | drivers removed. The phone restarts by itself after 15 minutes |

**When the second TEE route may be tried.** Only in two cases, and only after the first driver is unloaded and confirmed absent, with no new kernel warning:

1. The kernel has no `qcomtee` interface, because the firmware refused its test call at boot.
2. TrustZone answered with result 2, "unsupported request".

Every other answer ends the test and is logged with its number. That includes the loader's own error numbers, because I found no public list of them. A signature refusal would therefore stop the session and not try the second route.

`fp-session` accepts only the image whose source is its own checkout, with no local changes, and checks the image hash again right before the start.

**Results** are in `~/oneli/private/fp1/last`: `report.txt` ends with PASS, PARTIAL or STOPPED at a named step. `otp.bin` may identify the part and the unit. **Do not share or commit it.**

**Recovery.** The image is started with `fastboot boot` and never flashed. It covers `/debian` with an empty folder, so the installed Debian is not mounted. Any restart returns to cover3. `back` verifies `boot_a`, the cover and both batteries, and names every service that failed since the check before the test. There is nothing to uninstall.

## 2. Reconciliation with main and other work

- Patches 0001 to 0005 are unchanged and apply on main. **0006 is new:** it lets userspace read the interrupt line's level and pulse the reset. libfprint needs that, this session does not use it.
- They also apply after the current camera and touch stack (`touch-gpi-ring` `3347443`, 50 patches) and the inner display (`62386b8`). The combined device tree compiles and passes `check-shared`.

| Resource | Cover | Cover touch | Cameras | Inner display |
|---|---|---|---|---|
| GPIO40, GPIO42 | free | free | free | free |
| L9C | no | no | no | no |
| BOB, 3.320 V | not a direct user | not a direct user | **shared** | not a direct user |
| Serial block 1 (QUP1) | no | **shared**, I2C `a94000` | no | no |

**Package P's decision is applied:** [L9C and BOB](oneli-pack-telemetry.md). BOB stays at 3.320 V, 16 mV above L9C. Conditions: sensor information only, no camera, idle, stop after one failure, no voltage increase.

**New finding: the sensor's secure SPI (GPIO36 to 39, `spi@a88000`) is in the same serial block as the cover touch controller.** TrustZone uses one part, Linux the other. **[INFERRED]** They could disturb each other's clock or power. Touch is not in this image. If sensor init fails here, an unclocked block is one candidate cause, because Linux does not use it either. Test both together before any desktop image has both.

## 3. What is still unknown

1. Whether `fpctzapp64` accepts the shared FPC command numbers. Two other phones' TAs do.
2. **The exact part.** No known command returns its name. Init status 0 means the TA recognised a sensor it supports. The OTP bytes may help, their format is not public. The DZKJ schematic (`FPS`, `FPC15`, GPIO40, GPIO42) remains the direct way.
3. L9C and BOB under real capture. To be measured or judged before enrolment.
4. Whether the desktop kernel's `qcomtee` can load the TA. `fp-session check` also records what the installed system says about it.

## 4. libfprint on Debian 13

**Result: feasible without libfprint-TOD.** Debian 13 has 1.94.9. OpenDuo ships a match-in-TrustZone driver for that version. I ported it as `fpc_oneli` in `tools/fingerprint/userspace`. fprintd stays Debian's own package.

| Part | State |
|---|---|
| Engine and driver | ported to TA `fpctzapp64`, both TEE routes, state in `/var/lib/oneli-fingerprint` (0700) |
| Enrolment | **refused before any touch.** No Gatekeeper, Keymaster or RPMB code is included |
| Nothing enrolled | "no match" without asking for a touch, because fprintd checks for duplicates before enrolling |
| Device visibility | only with `FP_ONELI_FPC` set, the TA present and the sensor driver loaded |
| Packages | `build-libfprint OUT` on Debian 13 ARM64. Installs nothing. **Not run**, deb.debian.org is not reachable here |

**Missing for real use:** the enrolment token (Gatekeeper, writes RPMB), possibly a file service for the TA, and an fprintd service setting. All three wait for the result of this session. The commands beyond init are taken from OpenDuo's TA and are unproven here.

**Licences.** Contact program, engine and driver are GPL-3.0-or-later, so the resulting libfprint is too. QSEECOM transport BSD-2-Clause, `libqcomtee` BSD-3-Clause. No vendor file is in the repository.

## 5. Checks

| Check, all offline | Result |
|---|---|
| Patches on main, and on cameras, touch and inner display | apply, device trees compile |
| Changed kernel files, arm64, W=1 | compile, no warnings |
| `check-shared` | passes on six combinations, stops on six deliberate faults |
| Contact program, static arm64 | compiles. Command order as expected on both routes |
| Contact program's exit codes | only a delivered "unsupported request" allows another route. 11 other or failed answers do not |
| RAM sequence against a simulated phone | nine tests: both allowed route changes, ten refused ones, four faults caught by the power gate |
| Packing after the kernel step | run for real on stand-in kernel files: compile, ramdisk, checks, image, manifest |
| cat5 session against a simulated phone | pass, crash, wrong image, warm or stale battery, camera loaded, changed `boot_a`, wrong source, local changes, newly failed service |
| Engine | 38 checks with a stand-in TA |
| Driver inside libfprint 1.94.9 | 24 checks. Source was Ubuntu's 1.94.9 variant, not Debian's package |

**Not checked:** Debian's exact source, and anything on real hardware. The stand-in TA follows OpenDuo's description, so it cannot show that Oneli's TA behaves the same.

Repeat: `test/test_ramboot.py`, `test/test-session.sh`, `ENGINE=… test/run TEEC_DIR`, `test/run-libfprint SRC TEEC_DIR`.

## 6. Sensor evidence and security boundary

- Stock Android 14 loads `fpc1020_mmi.ko` and the FPC service, which starts `fpctzapp64`. There is no Goodix fingerprint service: [inventory](../evidence/oneli-fingerprint-stock-inventory-2026-12-22.json). `fpc1020` is a family label. The TA names about 45 parts.
- **TrustZone keeps the sensor bus.** GPIO36 to 39 stay reserved, no Linux SPI controller is enabled.
- **Images and matching stay in the TA.** Linux would store only an encrypted template database.
- **Enrolment writes to RPMB**, which cannot be backed up or rolled back and is shared with Android. It needs its own owner approval.
- **Root can use the TA interface.** Device nodes stay root-only. A match does not protect against someone who already has root.
- Never commit the TA, templates, tokens or OTP data. Passwords stay the fallback.

Prior art: [liuqin](https://github.com/yzddmr6/linux-sm8450-liuqin/pull/8) (same SoC, FPC1264, QSEECOM) and [OpenDuo](https://github.com/Andy1210/OpenDuo/tree/7be4deca49501fa3f4c28968179b621db0d207c6/fingerprint) (SM8350, `qcomtee`, Debian 13). Details in the [old text](https://github.com/Drzet/razr2022_nuc/blob/311a396/docs/handoffs/oneli-fingerprint.md).

## 7. Later gates, unchanged, each needs its own release

### Rejection gate, with `fprintd-verify` only

| Test | Attempts | Required |
|---|---|---|
| Owner's nine other fingers | 10 each, 90 total | 0 accepted |
| At least two other people, five fingers each | 10 each, 100 total | 0 accepted |
| No finger, cloth, wet or partial touch | 20 | 0 accepted |
| Enrolled finger | 50 | At least 45 accepted |
| Repeat 10 wrong and 10 right after a daemon restart, a reboot and a cold start | 60 | 0 wrong accepted |
| Database file missing or damaged (on a copy) | 5 | Refused, password works |

**One wrong acceptance ends the work.** Zero in 190 wrong-finger attempts only shows a false-accept rate below about 1.6 % at 95 % confidence. FPC's own rate for this TA is unknown.

### KDE, one at a time, each with a root shell open and a tested rollback

1. **Screen unlock** first. Debian 13's kscreenlocker 6.3.5 already ships a separate `kde-fingerprint` PAM service, so the password service can stay as it is.
2. **sudo**, with password fallback. Check that SSH sessions still ask for the password.
3. **SDDM login** last, and optional. SDDM has no parallel fingerprint prompt, and a fingerprint login does not unlock KWallet. Recommendation: password for the first login after boot.

Do not enable `pam-auth-update --enable fprintd`, because it changes every service at once. Use OpenDuo's limits as the model: password after a restart and after 72 hours, a 30 s pause after 5 misses, password after 20.

**Rollback.** `systemctl mask --now fprintd`, remove the PAM lines, `rmmod fpc1264_tee qseecomtee`, flash the previous image. RPMB state from enrolment remains.

## 8. Passkeys (WebAuthn/FIDO2)

Separate from fingerprint login. A fingerprint only confirms the user. A passkey also needs a provider to hold the private key.

- **Linux browsers still have no standard interface for a built-in passkey provider.** [credentialsd](https://github.com/linux-credentials) is the cross-desktop effort. Its TPM-backed provider is planned, not available.
- [kpasskey](https://github.com/Tojori/kpasskey) is the closest KDE fit: a virtual security key that confirms the user through polkit and PAM, so `pam_fprintd` would work. It calls itself a prototype and stores keys in KWallet, not in hardware.
- No supported way to keep passkeys in Oneli's TrustZone was found. The FPC TA's own FIDO commands are undocumented and must not be used.

**Recommendation:** use a hardware security key or an established password manager now. Review credentialsd after the KDE steps.

## 8. Supplementary source review

All four discussions were read in full on 22 December.

| Source | What it adds | Effect here |
|---|---|---|
| [liuqin kernel PR #7](https://github.com/yzddmr6/linux-sm8450-liuqin/pull/7) (closed; its work was merged through #8) | The reviewer objected to releasing GPIO36–39 and enabling SPI10, and suspected that of causing the boot failures and memory corruption reported there. The cause was never proven. | Confirms our GPIO-only choice |
| Same, final version | Requires `CAP_SYS_ADMIN` on the client device too, not only the supplicant device. Never accepted on a device in that form. | Our 0001 gates only the supplicant device. The client relies on the root-only node. Decide before enrolment which service account may use it |
| [liuqin kernel PR #8](https://github.com/yzddmr6/linux-sm8450-liuqin/pull/8) (merged) | Unlock, wrong-finger rejection and login after reboot passed on one tablet. **An earlier fingerprint kernel reset without a panic trace, cause unresolved.** | A reason to test in an isolated RAM image first |
| [liuqin userspace PR #11](https://github.com/yzddmr6/xiaomipad-6pro-mainline/pull/11) (closed) | The reviewer asked whether Gatekeeper/RPMB writes could damage a co-installed Android, and objected to a polkit rule that allowed one user without a password. No written answer appears there. | Added to the enrolment approval. Do not copy that polkit rule |
| [perpetua #240](https://github.com/denialwm/linux-perpetua/issues/240) (closed) | Plans a different interface (`fpc-qsee`, `/dev/qseecom_app`) for the same tablet. Confirms split ELF64 loading, 4 MiB image alignment and an RPMB listener (0x2000) for Keymaster. | 0002 covers ELF64. 0001 over-allocates to reach 4 MiB alignment: about 6.5 MiB contiguous for our 2.5 MB TA. The interface is still not settled, so ours stays out of the default build |
| [samcday/linux PR #23](https://github.com/samcday/linux/pull/23) (branch read) | Pixel 3a: fingerprint setup succeeded, then the loader stalled and the watchdog reset the phone. Reusing one memory pool stopped it. It also wipes each command buffer. | **Our 0001 had the old behaviour. Backported as 0005.** [INFERRED] It may be related to the liuqin reset; nothing proves it |
| Same | Range checks and single-file TA loading | Not taken. Our TA is split and the checks matter mainly for 32-bit SCM calls. Take them if 0001 is refreshed |
| [SM8450 issue #57](https://github.com/omnipha/linux-qualcomm-sm8450/issues/57) (search extract only) | Gatekeeper token creation fails with −30 when no RPMB listener runs | Confirms that enrolment cannot avoid RPMB |
