# Fingerprint · 24 December 2026 · desktop trial PASS, finger saved in KDE and recognised

## Desktop trial, released by the owner. Astra checks the tested result

**Result, 24 December 22:12, scripts `fb92deb`, kernel `fp3` from RAM: PASS.** Rear cameras, cover display, cover touch and fingerprint in one desktop. The rear cameras were not used in this trial.

| Check | Result |
|---|---|
| Saved in KDE's System Settings | three fingers: right thumb, right index, left index |
| Saved fingers | **4 of 5 recognised** |
| Fingers not saved | **0 of 5 recognised**, each judged on two pictures |
| Second picture | taken 7 times, after every miss. **It turned one miss into a match**, the other 6 stayed refused |
| Stored data | changed only by the 4 recognised touches |
| Restart, crash | none in this start |

Ten touches show that it works. They do not show how rarely a wrong finger is accepted. The owner has since dropped the long test as a condition for screen unlock, see section 7. It stays off until the final kernel.

**For the kernel to be installed:** `tools/fingerprint/options.sh` and `patches`, unchanged since `2825d05b`. The program part in `tools/fingerprint/desktop` works with any kernel that has them, but `fp-desktop` accepts only this trial's kernel name.

**What happened on the way:**

**First try on 24 December, `f504e34`: stopped before anything was installed.** The login module `pam_fprintd` is on the phone already (`fprintd` and `libpam-fprintd` 1.94.5-2, no file in `/etc/pam.d` uses it). Corrected.

**Second try, `edd0653`: no crash.** The desktop started from RAM up to the login screen, cover touch works there. The sensor and storage services started and stopped without an error in the log. The owner tapped "Shut Down" by accident while trying touch without a keyboard (`sddm: PowerOff` at 113 s, orderly shutdown). No finger was saved.

**Why the Bluetooth keyboard failed:** `build-ramboot` builds in a folder of its own and did not link `btfw`, `gpufw` and `wififw`, so the ramdisk had no Bluetooth firmware (`qca/hpbtfw21.tlv`, -2). Corrected there, and `fp-desktop` adds the files to the finished image, same kernel. The inner display and inner touch builds link them already.

**Third try, `8156669`, 24 December 21:54: the kernel and KDE part works.** Started from RAM, the owner logged in with an external monitor and saved one finger in KDE's System Settings. Ten touches with `phone-setup touches`: **saved finger 3 of 5, other fingers 0 of 5.** The two misses are open. 3 of 5 is no better than the RAM tests (17 of 25),  **Five more touches at 21:58:** at least three recognised, one refused, the first result is missing in the paste. The log shows one image for every touch, so **the second image was never taken after a miss. My mistake:** Oneli's TA reports a changed template even after "no match", and the code gave up there. Fixed with tests, not yet on the phone. Tuning is userspace only and does not hold up the kernel. No login use.

**The check itself had a mistake (found through the owner's question):** `fprintd-verify` without a finger compares only the first saved one. If several were saved in KDE, touches with the others counted as misses. So **the numbers of the third try may be too low and are not to be used.** The check now accepts any saved finger and lists them. How many the owner saved is not known yet.

**Stored templates:** the desktop version never stored a change after "no match", only after a match. The earlier RAM program (`oneli-fp-enrol`) did store it, so its template may contain touches of unknown fingers. That template is not used on the desktop and must not be used later. The fixed version loads the stored database again after every "no match".

**For the kernel with two built-in screens:** check that the login window has the keyboard input on the screen in use. Owner's remark. Here the login used the cover only.

Everything is in `tools/fingerprint/desktop`. One owner session, one start from RAM:

| Command on cat5 | What it does |
|---|---|
| `fp-desktop` | builds the library (minutes, **no kernel build**), prepares the phone, starts the desktop image from RAM, opens the sensor once |
| *in KDE* | the owner saves one finger in System Settings, Users |
| `fp-desktop check` | ten touches: five with the saved finger, five with others |
| `fp-desktop back` | cover3 again, test parts removed. Saved finger and identity stay on the phone, private copy on cat5 |

**Kernel:** the finished one from tonight's sessions (`fp3`: rear cameras, cover touch, all six fingerprint patches). `fp-desktop` takes the normal desktop image of that build, not the test image. **That desktop image has never been started.** So this is also the first start of cameras, cover touch and fingerprint together under KDE.

**To look at when checking the result:**

1. **It writes to the installed Debian**, which no fingerprint session did before: one library, two service files, one module rule, the modules of the test kernel, and two private folders in `/var/lib`. `boot_a` is not written.
2. **RPMB may be written by keymaster64** when a finger is saved. No new identity is ever made: without the existing one, saving is refused.
3. **Second image in one touch (new).** After a "no match", if the finger still rests, one more image is taken and judged by the TA. This helps the owner's finger, and **it also gives a wrong finger a second chance per touch.** Later rejection numbers must be measured with it.
4. **Your release at `1a53158`** covers the camera desktop without fingerprint. This trial does not replace that candidate.
5. The owner dropped the long rejection test as a condition for screen unlock (section 7).

**No login use.** KDE's lock screen has its own fingerprint service, in newer packages under `/usr/lib/pam.d`. For the trial **one file is added, `/etc/pam.d/kde-fingerprint`, which switches that service off.** `fp-desktop back` removes it. No existing PAM file is changed, and the installer stops if any other service uses `pam_fprintd`. Checked with the real `pam_fprintd` and a simulated sensor: unlocks without that file, "no reader" with it, and saving in KDE is not affected.

**How it works:** Debian's fprintd stays as it is and is only pointed at our library in `/usr/local/lib/oneli-fingerprint`. Its package libfprint is not replaced. The drivers and the RPMB service start with fprintd on demand and stop with it, so nothing new runs at boot. The TA is read from the phone's modem partition and not copied.

| Checked offline | Result |
|---|---|
| Engine, second image: only after "no match", never a third, not after a lifted finger or a TA error | 113 checks pass |
| Driver in libfprint 1.94.9, both routes | 30 checks pass |
| **Real fprintd 1.94.3 with a simulated sensor** | save, list, match, wrong finger refused three times, duplicate noticed, delete. Without the identity: refused, none made |
| `fp-desktop` and installer against a simulated phone | 77 checks pass, among them no Wi-Fi, a service that uses the login module, wrong image, sensor does not open |
| Service files | accepted by systemd |
| **Not checked** | Debian's own libfprint source (Ubuntu's variant was used, Debian's server is not reachable here), the build on cat5, fprintd's sandbox with the real devices, KDE itself, everything on the phone |

**For the inner touch agent:** his kernel needs the fingerprint recipe of `2825d05b`, see "For the kernel that gets installed" below. After a PASS here the owner passes this on to him. The program part does not depend on the kernel name.

---

# Earlier results of 24 December: sensor, capture and enrolment work, other fingers are refused

**Result, 24 December 19:42, image `db7271bd`, source `89a49edf`: PASS.** Motorola's trusted application (TA) `fpctzapp64` answers Linux over the mainline `qcomtee` driver and recognised the sensor on the first attempt. Return to cover3 was started. Its final check was not in the pasted output.

| Measured | Value |
|---|---|
| TA files | 9 of 9 hashes, loaded with result 0/0, reported name `fingerprint` |
| TA build | FPC release build of 1 November 2022, `buildid_md5` 277bd40c24ffc522d6343fb457c107f9 |
| Sensor init, OTP, sleep | all status 0 |
| L9C | 3.304 V while the sensor was on, off afterwards. BOB 3.320 V |
| Kernel | no fault. QTEE version is reported as 0.0.0, loading works anyway |
| Interrupts | 52 edges during init, OTP and sleep. **Unexplained**, to be looked at before a capture test |
| OTP | 53 bytes set, last one at 108. Private, not decoded, so the exact part is still unknown |

**What follows**

- **The imported QSEECOM driver is not needed for loading the TA or sensor init** (patches 0001, 0002, 0005). Later finding: enrolment needs them for keymaster64.
- The shared FPC command numbers for build info, init, OTP and sleep are right for Oneli's TA. Capture and matching commands are still unproven.
- 16 mV between BOB and L9C was enough for init. That says nothing about a capture.
- This is one run on one phone.

## Enrolment, 24 December 20:25: works, other fingers refused

Image `285f3d5d` with scripts from `23ce6704`. The owner typed WRITE.

| Step | Result |
|---|---|
| keymaster64 | interface 4.1, application 4.1012. Its key and the enrolment token were accepted |
| RPMB | 3 writes, none failed, all after WRITE. One identity made, uid `0x4f4e4501` |
| Enrolment | saved after 20 accepted touches, stored, loaded again |
| Same finger | 4 of 5 recognised |
| "Other fingers", first run | 5 of 5 recognised, **but these were touches of the saved finger.** The instruction was unclear |
| **Other fingers, second run 20:28** | **0 of 5 recognised, as required** |
| Same finger, second run | **1 of 5 recognised. Open** |

**The stop recorded at `f62a400` is lifted.** The second run used the template of the first one, made no new identity and wrote nothing to RPMB.

**Recognition, third run 20:35, saved finger only: 7 of 10.** The TA gave a clean answer each time (11/4 status 0), no RPMB write, no fault. So the three misses are the TA's own "no match", not an error in our program. All runs with the saved finger together: 17 of 25. The second run (1 of 5) may contain wrong fingers.

**Why, from the saved logs of all 30 touches:** nothing separates hits from misses. Every capture was accepted by the TA (status 0, detail word 0), and the time before the touch does not matter. The enrolment ran to the TA's maximum of 20 touches, while OpenDuo's ended after 12 to 18 because the finger was covered. **[INFERRED]** The template is incomplete, and the narrow sensor often sees a part that was not saved. The TA gives us no quality value, so a noisier image from the 16 mV supply margin is not excluded.

**Not good enough yet:** the later gate asks for 45 of 50. Before it, save the finger again with more varied positions, or save it twice. Neither needs a new RPMB identity. liuqin also reports failed genuine attempts with the same kind of sensor.

**For the kernel that gets installed:** it needs all six fingerprint patches and `CONFIG_TEE_QSEECOM=m`, as in `tools/fingerprint/options.sh` at `2825d05b`. **The recipe at `49e81e45`, which `claude/inner-touch` uses, has only three and cannot save a finger.** Checked: all six apply with cameras, both displays and both touch panels, the device tree compiles and `check-shared` passes. No further fingerprint test is needed before the freeze. Saving, retries and a second image during one touch are userspace. Only the sensor supply voltage is fixed in the kernel, and it stays.

**Session closed.** All phone work so far is done without an installation. Next: the desktop trial at the top.

**Five refusals are a first look, not the rejection gate** (190 attempts, section 7). No PAM, no KDE login before that gate.

## How the enrolment session was built

Source **`23ce67049e1c9028b781e055c5e8695db6f34a71`**. The owner approved the offline preparation on 24 December. **A return to Android is not planned.** The permanent write itself is approved by typing WRITE during the session, not before.

```
cd ~/oneli/fp-src && git fetch -q origin claude/oneli-fingerprint && git checkout -q --detach 23ce67049e1c9028b781e055c5e8695db6f34a71 && tools/fingerprint/ramboot/fp-session
```

**First try, 24 December 20:20, image `285f3d5d`:** stopped at the storage read. UFS 3.1, RPMB region 0 with 16 MiB, reliable writes of 64 frames. The first command after a start answered "unit attention, 29/00". Corrected, the check now clears it first. keymaster64 was not contacted, **nothing was written.**

| Step, all in one start | Writes to RPMB? |
|---|---|
| Firmware hashes, drivers | no |
| Storage: one counter read | no |
| Check: keymaster64's version, its key handed to the fingerprint TA. The storage service refuses every write | no |
| **Stop until the owner types WRITE on cat5** | |
| One Gatekeeper identity, one enrolled finger | **yes, permanent** |
| Same finger five times, at least four must be recognised | possibly, by keymaster64 itself |
| Five other fingers, none may be recognised | possibly |

- **What the write is:** one Gatekeeper record for uid `0x4f4e4501`, which Android never uses, with a random secret. It is made once and never repeated by itself. Android's own records are not addressed. Nobody has tested what they do with it afterwards.
- **What stays:** the identity and the encrypted template are saved in `~/oneli/private/fp1/identity.tar` on cat5 and used again in later starts. **If that file is lost, the record in RPMB stays but is useless, and a new one is needed.** Never commit it.
- **QSEECOM is needed after all, but only for this.** keymaster64 is an older kind of application that mainline cannot reach. Loading the TA and reading fingers work without it.
- **Data layout:** the empty-database test showed that Oneli's TA uses OpenDuo's command layout, not liuqin's. The enrolment sequence is therefore OpenDuo's, the storage service liuqin's.
- **Stops by itself** if keymaster64 is not version 4.1 with application 4.540 or newer, the only one liuqin covers. The version is then in the report.
- Five other fingers are a first look, not the rejection gate in section 7. No PAM, no KDE login, nothing installed.

## Second session, 24 December 20:00: sensor PASS, works together with cover touch

Image `dd49a026`, source `cb95c559`, base `ddc4009` plus 0003, 0004, 0006.

| Test | Result |
|---|---|
| Nobody touches, 5 s | quiet |
| Five touches, sensor alone | **5 of 5 good images on the first try each**, taken and judged inside TrustZone |
| Database | an empty encrypted one stored in RAM and loaded again |
| L9C afterwards | off |
| QSEECOM patches | not in this build. Not needed for reading fingers |
| Interrupts | exactly 52 at every open, 18 to 38 per touch. Same count twice, so it belongs to the sensor's start |
| **Four captures while a finger slides on the cover** | **4 of 4 good, 387 cover reports meanwhile, no bus error, no kernel fault** |
| Cover alone, 6 s before and 6 s after | **0 reports both times.** See below |

**The phone did not stop.** The USB connection to cat5 dropped briefly at 71 s, while the phone was held with both hands. The kernel ran on (uptime 170 s when checked) and the test finished by itself at 86 s. An earlier version of this file suspected a crash. That was wrong.

**The script's verdict is "cover failed"**, because of the two cover-only steps. After the drop the owner could not see the last instruction. For the first one the likely reason is the short 6 s window right after the controller started [INFERRED]. The controller itself works: 387 reports in the same start, and its own KDE trials passed. Not repeated, it would not change a decision.

**The shared serial block is no obstacle** in this test: TrustZone and Linux used it at the same time. One run, about 15 s. Long use and suspend are not tested.

## How that session was built

**Released by the owner on 24 December** ("carry on with next tests", all in one, no restarts unless necessary). Source **`cb95c5597bc2c5942adc833b98ee1d2fd69014ef`**. The kernel is built on cat5 and is used again.

- **Base:** the prepared desktop with rear cameras and cover touch, `claude/touch-gpi-ring` `ddc4009`, plus patches 0003, 0004 and 0006. 56 patches in all. This is close to one final desktop. Cameras are in the kernel but their drivers are not loaded in this test.
- **It is not that branch's release candidate.** Its own image must still be built without fingerprint, as Astra decided at `1a53158`.

```
cd ~/oneli/fp-src && git fetch -q origin claude/oneli-fingerprint claude/touch-gpi-ring && git checkout -q --detach cb95c5597bc2c5942adc833b98ee1d2fd69014ef && tools/fingerprint/ramboot/fp-session
```

| Test | Pass |
|---|---|
| Quiet for 5 s, nobody touches | no false finger |
| Five touches | five good images, taken and judged inside TrustZone. At most eight tries |
| Database | an empty encrypted one is stored in RAM and loaded again |
| Cover touch alone | reports arrive |
| Four captures while a finger slides on the cover | both work together, no bus error |
| Cover touch afterwards | still reports |

Interrupts are counted per step, to explain the 52 of the first run. **No enrolment, no matching, no RPMB, nothing stored on the phone.** The phone stays in the test image until `fp-session back`, and the same command repeats the tests there, also with corrected scripts.

| | |
|---|---|
| Branch | `claude/oneli-fingerprint`, based on main `92165310` |
| Changed paths | `tools/fingerprint/`, this file. The old CI build workflow is removed, cat5 builds |
| Default build | unchanged. All patches stay optional |
| Not included | capture, enrolment, RPMB, Gatekeeper, PAM, any BOB change |
| Replaces | the 22 December runbook ([old text](https://github.com/Drzet/razr2022_nuc/blob/311a396/docs/handoffs/oneli-fingerprint.md)) and its pins, including PR 26 |

## 1. First session, done

Image `db7271bd` from `89a49edf`. By the owner's decision of 24 December there are as few checks and restarts as possible and no battery checks. Results are in `~/oneli/private/fp1` on cat5. `otp.bin` there may identify the part and the unit. **Do not share or commit it.** Every image is started with `fastboot boot` and never flashed. Any restart returns to cover3.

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

**New finding: the sensor's secure SPI (GPIO36 to 39, `spi@a88000`) is in the same serial block as the cover touch controller.** TrustZone uses one part, Linux the other. **[INFERRED]** They could disturb each other's clock or power. Touch is not in this image. Sensor init works with the block unused by Linux. Tested together on 24 December without a fault.

## 3. What is still unknown

1. Whether capture, matching and database commands work as on the two other phones. Init, OTP and sleep do.
2. **The exact part.** No known command returns its name. Init status 0 means the TA recognised a sensor it supports. The OTP bytes may help, their format is not public. The DZKJ schematic (`FPS`, `FPC15`, GPIO40, GPIO42) remains the direct way.
3. L9C and BOB under real capture. To be measured or judged before enrolment.
4. Why the sensor line gave 52 interrupts during init.

## 4. libfprint on Debian 13

**Result: feasible without libfprint-TOD.** Debian 13 has 1.94.9. OpenDuo ships a match-in-TrustZone driver for that version. I ported it as `fpc_oneli` in `tools/fingerprint/userspace`. fprintd stays Debian's own package.

| Part | State |
|---|---|
| Engine and driver | ported to TA `fpctzapp64`, both TEE routes, state in `/var/lib/oneli-fingerprint` (0700) |
| Enrolment | included since the desktop trial. Uses the existing identity, never makes one |
| Nothing enrolled | "no match" without asking for a touch, because fprintd checks for duplicates before enrolling |
| Device visibility | only with `FP_ONELI_FPC` set, the TA present and the sensor driver loaded |
| Library | `build-libfprint OUT` on Debian 13 ARM64 makes one file and no package. Installs nothing. **Not run** |

Token, storage service and fprintd setting are in `desktop/`.

**Licences.** Contact program, engine and driver are GPL-3.0-or-later, so the resulting libfprint is too. QSEECOM transport BSD-2-Clause, `libqcomtee` BSD-3-Clause. No vendor file is in the repository.

## 5. Checks

| Check, all offline | Result |
|---|---|
| Patches on main, and on cameras, touch and inner display | apply, device trees compile |
| Changed kernel files, arm64, W=1 | compile, no warnings |
| `check-shared` | passes on six combinations, stops on six deliberate faults |
| Contact program, static arm64 | compiles. Command order as expected on both routes |
| Contact program's exit codes | only a delivered "unsupported request" allows another route. 11 other or failed answers do not |
| RAM sequence against a simulated phone | ten tests: both allowed route changes, ten refused ones, faults, second run without a restart |
| Packing after the kernel step | run for real on stand-in kernel files: compile, ramdisk, checks, image, manifest |
| cat5 session against a simulated phone | pass, early stop and rerun, crash, wrong image, local changes, changed `boot_a`, newly failed service |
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

## 7. Later steps

**Owner's decision, 24 December 22:18: the long rejection test below is no longer a condition for unlocking the screen by finger.** Basis: 15 touches with fingers that were not saved, none accepted, the last five on two pictures each. That does not measure how rare a wrong acceptance is, and the owner was told so. The password always stays available. Screen unlock is prepared for the final kernel, it is not switched on yet. If a finger that is not saved ever unlocks the screen, switch it off.

**Owner's decision, 24 December 22:21: `sudo` by finger as well.** **Admin password windows (polkit) are included since 22:58**, so one command switches everything. KeePassXC 2.8 uses the same service for its quick unlock [not tested]. Switched by `sudo oneli-finger-login on|off [screen|sudo|admin]`, which the installer puts on the phone. It is off until the owner switches it on, and a repeated installation keeps his choice. KDE has no setting for this, it only saves and deletes fingers. The login after a start is not changed and asks for the password.

| Tested with the real `sudo`, `pam_fprintd` and fprintd, sensor simulated | Result |
|---|---|
| Right finger | accepted without a password |
| Wrong finger, twice | goes on to the password. The right one works, none is refused |
| No sensor, or login module missing | password as always, no delay |
| Lock screen service, ours and KDE's own | right finger accepted, wrong refused, off means "no reader" |
| Admin window service `polkit-1` | right finger accepted, wrong one goes on to the password |
| Switched off | `sudo` file identical to before, our copy of `polkit-1` removed |

Not tested: on the phone, KDE's real lock screen, SSH (the module's source skips remote sessions).

### Rejection test, optional, with `fprintd-verify` only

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
- Newer small projects (checked 24 December, not tried): [linux-id](https://github.com/matejsmycka/linux-id) confirms with fprintd but needs a TPM, [passless](https://lib.rs/crates/passless-rs) acts as a virtual security key with its keys in files or `pass`.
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
