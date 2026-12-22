# Fingerprint · 22 December 2026 · FPC sensor, supported route found, not yet proven on Oneli

**Decision.** Motorola's stock software drives an **FPC (Fingerprint Cards)** sensor, not Goodix. Matching runs in the signed trusted application (TA) `fpctzapp64`. Working Linux support for this kind of TA exists on the same SoC (Xiaomi Pad 6 Pro, SM8475), including rejection of a non-enrolled finger. No custom matcher is needed and none is proposed.

**Remaining blocker.** Linux has never spoken to Oneli's own TA. Until that works and rejection is measured here, enrolment, KDE login, screen unlock and sudo stay untouched. Passwords remain the only login.

- **Status.** Astra accepted the offline delivery on 22 December and approved the optional DTS patch for more *offline* work. Hardware stays deferred until cold-start isolation is complete.
- Branch `claude/oneli-fingerprint`. Validation pins: PID 1 builder `4bf5ed718f052b583a7ac38fc7332782a4acdf0d` and fingerprint sources `abef9540e598c12224b77b5f377779d4b42ecd3e`. The [six-start qualification](https://github.com/Drzet/razr2022_nuc/blob/5d0db9e0bd63ee5ce638e17d22e49b19fd719b28/docs/notes/init-handoff-race-2026-12-22.md) covers the guard alone. Default build unchanged; `EXTRA_PATCHES` stays optional.
- Changed paths: `tools/fingerprint/`, two `oneli-fingerprint-*` workflows, `docs/evidence/`, this file.
- Historical build only: `af52fd95`, [build and checks](https://github.com/Drzet/razr2022_nuc/actions/runs/51102072890) on `b4e0fc0531`: kernel, both modules, binding check, DTB alone and with the camera patches, probe mock test. Stock inventory at [`9a346184`](https://github.com/Drzet/razr2022_nuc/actions/runs/51074921556). No handset was used.
- **Stop condition.** No handset step is released here. Complete the new build checks in section 6 before hardware. Package P must separately clear sensor power before step 3.

## 1. Which sensor

| Evidence | Finding |
|---|---|
| Stock Android 14 package, [inventory](../evidence/oneli-fingerprint-stock-inventory-2026-12-22.json) | `init.mmi.overlay.rc` line 19 loads `fpc1020_mmi.ko`. The fingerprint service is `android.hardware.biometrics.fingerprint@2.1-service-fpc`. There is no Goodix fingerprint service. `goodix_fod_mmi` is blocklisted. |
| Same package, modem image | `fpctzapp64.mdt` and `.b00`–`.b07`, ELF64. All nine hashes match the [October manifest](https://github.com/Drzet/razr2022_nuc/blob/286573a/docs/vpu/2026-10-11-radio-non-hlos-firmware-manifest.json), which had listed them only because "fpc**tzap**p" matched its GPU `zap` filter. |
| Service binary | Uses `libQSEEComAPI.so` and starts `fpctzapp64`, so it uses the QSEECOM command interface. |
| [Motorola DT](https://github.com/MotorolaMobilityLLC/kernel-devicetree/blob/90fa7be1db5bd47202673d4431408659149a7359/qcom/cape-oneli-fingerprint.dtsi) and all four stock overlays (October extraction) | Both `fpc,fpc1020` and `goodix,fingerprint` nodes are enabled on the same pins, so DT alone cannot decide. IRQ GPIO40, reset GPIO42, supply L9C at 3.3 V. |

**Exact part: unknown.** `fpc1020` is a family label. The TA carries names for about 45 parts, among them FPC1264, FPC1542, FPC1552 and FPC1553. The October schematic record has no fingerprint page. The owner can settle this without the handset by searching the DZKJ schematic for `FPS`, `FPC15` or the nets on GPIO40/GPIO42. Otherwise the TA may report it in step 2.

The public package has the same build label as the handset (U2SLS34.1-42-14-11). The files on the phone still need the hash check in step 2.

## 2. Existing Linux support

| Project | Hardware | Relevance |
|---|---|---|
| [liuqin kernel](https://github.com/yzddmr6/linux-sm8450-liuqin/pull/8) and [userspace](https://github.com/yzddmr6/xiaomipad-6pro-mainline/blob/24d5ccd89d46240e385611d8b81b07d96e849477/docs/FINGERPRINT.en.md) | SM8475, FPC1264, TA `fpcliu`, also IRQ GPIO40 and L9C | **Closest.** Reports same-finger acceptance, other-finger rejection, lock-screen unlock and login after reboot, on one unit with one account and one finger. Some genuine attempts failed. No error rates. Suspend untested. |
| [OpenDuo](https://github.com/Andy1210/OpenDuo/tree/7be4deca49501fa3f4c28968179b621db0d207c6/fingerprint) | SM8350, FPC in the power button, TA `fpcrel` | Debian 13 packaging of libfprint 1.94.9 and lock-out rules. Uses mainline `qcomtee`. GPL-3.0-or-later. I found no recorded test with a non-enrolled finger. |
| [goodix-fp-spi-linux](https://github.com/wrobelda/goodix-fp-spi-linux/tree/4663eb9019f5721d62984d3a81e642c7ac8ef530) | SM8250, Goodix GF3626, TA `gfenu` | Its **TEE driver and supplicant are reusable**, and liuqin builds on them. Its Goodix protocol and libfprint driver are **not** usable with an FPC TA. |

Upstream libfprint has no driver for a TEE-hosted FPC sensor.

liuqin and OpenDuo use the same command numbers for build info, sensor init, capture, enrol and identify with two different FPC TAs. **[INFERRED]** `fpctzapp64` follows them too. Step 2 tests this with harmless commands first.

**Route chosen: QSEECOM**, as on stock and liuqin. `qcomtee` stays as the alternative if loading fails. The QSEECOM driver is not upstream and its user ABI is provisional.

## 3. Security boundary

- **TrustZone keeps the sensor bus.** GPIO36–39 stay reserved and no Linux SPI controller is enabled. liuqin's shipped DT released GPIO36–39 and enabled SPI. I did not copy that. I used its earlier GPIO-only driver, which its authors also exercised for unlock and other-finger rejection.
- **Images and matching stay in the TA.** Linux stores only an encrypted template database.
- **Enrolment needs a signed token** from Gatekeeper in the stock Keymaster TA. This **writes to RPMB**, a secure storage area that cannot be backed up or rolled back. It needs its own owner approval.
- **Root can use the TA interface.** The device nodes must stay root-only (`60-oneli-fingerprint.rules`). A fingerprint match is a yes/no answer to Linux. It does not protect against someone who already has root.
- Never commit the TA, templates, handles, tokens or sensor OTP data.

## 4. What is ready

| Item | Purpose | Check |
|---|---|---|
| `patches/0001`, `0002` | QSEECOM TEE driver, plus ELF64 TA loading | Image, module link and modpost pass |
| `patches/0003` | Power, reset and IRQ only, `/dev/fpc1020` | As above, binding check passes |
| `patches/0004` | Oneli DT node and L9C. **Approved for offline work only** | DTB builds alone and with the camera agent's nine patches (`79d6d85`). Reserved GPIO ranges confirmed in both |
| `patches/0005` | **New.** Fixes how 0001 allocates and wipes the buffer for each TA command, see section 8 | Builds. Not run on a device |
| `check-rails.py` | Lists who shares L9C and BOB in a built DTB, and fails if L9C gains another user | Passes on the combined DTB |
| `options.sh` | Selects all five for an optional build | Applies on the 18 default patches of `b4e0fc0531` |
| `oneli-fp-probe.c` | Two diagnostic modes. Contains no enrol, match, database, Keymaster or RPMB command | Mock test confirms the exact command sequence |
| `fpctzapp64.sha256`, `60-…rules`, `oneli-fp-modprobe.conf` | TA identity, root-only nodes, no automatic loading | Hashes match October. Rules and blacklist not tested on a device |

Current reduced-build [artifact 17570471787](https://github.com/Drzet/razr2022_nuc/actions/runs/51111893988/artifacts/17570471787) supersedes both earlier artifacts for this pin. ZIP SHA-256 `1c2555b3167a9722373a418df47577c61e2014260717442b0545d31dda909945` and all four manifest entries independently verified. Probe digest unchanged. Do not install CI modules or DTB.

Historical artifact [17566829564](https://github.com/Drzet/razr2022_nuc/actions/runs/51102072890/artifacts/17566829564), kept 90 days. It replaced 17556100814, which lacks 0005. Probe SHA-256 `491c8c51aded203f8ccbd9eb63a47609851da6cdc548173103657ac75df68124`, unchanged. **Do not install its `.ko` or DTB files**: they come from a reduced CI config and will not match a lab kernel. Use the current verified probe only after approval. The full lab build and a combined camera + fingerprint kernel have not been built.

**Not built:** the Oneli port of liuqin's enrol/match client and the libfprint driver. They depend on the replies from step 2. liuqin's driver targets libfprint-TOD 1.95.1, while Debian 13 has 1.94.9 without TOD, so OpenDuo's packaging is the better base there. Check licences before mixing: liuqin's client is BSD-2-Clause and its driver LGPL-2.1+, OpenDuo is GPL-3.0+.

## 5. Power: L9C, BOB and the cameras

**Package P owns the offline rail assessment.** Record the signed-off recommendation and evidence link here before step 3. Pending. No regulator changes are authorized.

**Result.** The fingerprint patch keeps Motorola's 3.3 V and does not touch BOB. The present BOB setting leaves only **16 mV** nominal above L9C. That is probably less than the regulator needs under load, but it is 20 mV more than stock's own explicit votes. The likely effect is a lower, noisier sensor supply, not overvoltage. **[INFERRED]**

| Rail | Stock request | Our Linux | Note |
|---|---|---|---|
| L9C (PM8350C LDO9) | 3.300 V, max 3.308 V, HPM | 3.300 V → **3.304 V** on the 8 mV grid | Off until the sensor device is opened |
| BOB (PM8350C) | 3.296 V, plus 3.008 V AUTO while active. Range 3.008–3.960 V | min 3.320 V → **3.320 V** on the 32 mV grid, AUTO | Already in the default build |
| Nominal margin | **−4 mV** | **+16 mV** | BOB minus L9C |

Sources: Motorola [regulators](https://github.com/MotorolaMobilityLLC/kernel-devicetree/blob/90fa7be1db5bd47202673d4431408659149a7359/qcom/cape-regulators.dtsi) and [fingerprint overlay](https://github.com/MotorolaMobilityLLC/kernel-devicetree/blob/90fa7be1db5bd47202673d4431408659149a7359/qcom/cape-oneli-fingerprint.dtsi), also found in the extracted stock DTs; our `sm8475-motorola-oneli.dts`.

**Dropout**

- **I found no public dropout figure for this LDO.** Do not treat 16 mV as sufficient.
- Stock cannot work from its explicit votes alone. **[INFERRED]** Power firmware (AOP) raises BOB for its child LDOs. Qualcomm's vendor binding describes a headroom vote for this, but the published Oneli DT does not set one, so the firmware default is unknown.
- Mainline sends no headroom vote and defines no dropout for these LDOs. Enabling L9C will therefore not raise BOB from the Linux side.
- Sensor current is unknown. Motorola's driver names a load value but never applies it.
- Stock also lists L9C at 2.96 V for an SD slot the Razr is not known to have. **[INFERRED]** An inherited entry. It means the real stock L9C voltage is not proven.
- liuqin runs its FPC1264 at 2.96–3.008 V. That is a different, confirmed part. **Do not lower Oneli's voltage** on that basis while our part number is unknown.

**Cameras**

- Cameras **do not use L9C**, and no GPIO overlaps.
- They **do share BOB**: WL2864C input 2, and the fixed 2.8 V supplies on GPIO121 (front) and GPIO122 (main). The current camera patches describe the first two.
- Stock load requests for the ultrawide camera add up to about 258 mA on BOB-fed rails (VIO 7, AVDD 132, focus 119).
- 2.8 V camera rails have 520 mV nominal margin at 3.320 V, so **the cameras do not need a higher BOB**. The risk runs the other way: camera load steps could use up L9C's small margin.

**Decision needed: BOB floor**

| Option | L9C margin | Consequence |
|---|---|---|
| **A. Keep 3.320 V** (current) | 16 mV | No new risk to other rails. Sensor supply may sag |
| **B. Raise to 3.416 V** | 112 mV | Within stock's 3.960 V limit. Sony's SM8450 phones use this setting (3.400 V requested) with the same PMIC. Costs some power |

BOB also feeds UFS (L7B), the USB repeater and DP switch (L2B) and the radio (L7E). **B must be its own shared change with its own cold-start test, never part of the fingerprint kit.** My recommendation: keep A for steps 1 and 2, where L9C stays off, and decide before step 3.

**What would settle it**

1. PM8350C LDO dropout and default headroom from Qualcomm documentation, or
2. L9C and BOB measured with the sensor active, once with cameras closed and once with the ultrawide camera streaming. L9C should stay close to 3.30 V.
3. Confirmation from the schematic that L6/L9/L11 are fed from BOB on this board.

## 6. Owner validation plan

Do not start during cold isolation. Each step needs owner approval. Stop at the first failure, and keep the current image as fallback.

**Step 1 · Kernel only.** Use a clean host checkout with the lab inputs and a disposable kernel worktree. The builder resets ~/oneli/linux-ncm. Preserve the qualified rollback image and matching modules separately. Use the exact immutable commits below and keep 0001–0005 together. Do not mix camera, audio or other experimental patches into the lab build.

[Pinned CI rerun](https://github.com/Drzet/razr2022_nuc/actions/runs/51111893988) · [qualification workflow](https://github.com/Drzet/razr2022_nuc/blob/7aaf339f042ad9c6e6b5b98a40c4ef126f4b5577/.github/workflows/oneli-fingerprint-build.yml). Passed. Both checkout SHAs and the guarded init blob were checked. The static ARM64 lab init compiled separately. All five patches applied in order. Reduced Image, modules, modpost, binding, board DTB, camera coexistence DTB, rail checks and probe tests passed. Full lab image and matched module archive remain pending.

**Required evidence before hardware:** the previous run 51102072890 and artifact 17566829564 cover the old stack only. Record the new hosted result and the separate full lab build result. Require a successful full build, exact image and matching module archive SHA-256, module stamp, release, guarded init and local firmware checks before step 1 boot. Never substitute reduced CI artifacts or select by modification time.

Build on the lab host:

```
cd ~/oneli/razr2022_nuc && git fetch -q origin 4bf5ed718f052b583a7ac38fc7332782a4acdf0d abef9540e598c12224b77b5f377779d4b42ecd3e && git worktree add --detach ~/oneli/fp-build-4bf5ed7-abef9540 4bf5ed718f052b583a7ac38fc7332782a4acdf0d && cd ~/oneli/fp-build-4bf5ed7-abef9540 && git checkout abef9540e598c12224b77b5f377779d4b42ecd3e -- tools/fingerprint && test "$(git rev-parse HEAD)" = 4bf5ed718f052b583a7ac38fc7332782a4acdf0d && test "$(git hash-object tools/native-shell/init.c)" = c14c1cfdd154bc03296529b94996ffa033cdae48 && ( set -e; . tools/fingerprint/options.sh; test "$(printf '%s\n' $EXTRA_PATCHES | sed -E 's|.*/([0-9]{4})-.*|\1|' | paste -sd, -)" = 0001,0002,0003,0004,0005; RELEASE=0 BASE=union bash tools/native-shell/build-combined.sh )
```

**Before the first boot**, copy `oneli-fp-modprobe.conf` to `/etc/modprobe.d/` and `60-oneli-fingerprint.rules` to `/etc/udev/rules.d/` on the phone. Only proceed under separate owner approval with the verified matching image and module set.
Pass: starts match the unchanged control, and dock, Wi-Fi, Bluetooth, short power press and 5 s power-off all still work. `lsmod | grep -E 'qseecomtee|fpc1264'` prints nothing.

**Step 2 · TA only, sensor off.** With `fpctzapp64.sha256` and the probe in the current folder, as root:

```
P=$PWD; cd /mnt/fw/image && sha256sum -c $P/fpctzapp64.sha256 && cd $P && ls -L "$(cat /sys/module/firmware_class/parameters/path)/fpctzapp64.mdt" && modprobe qseecomtee && ls -l /dev/tee* && ./oneli-fp-probe --build-info
```

Pass: nine `OK` lines, all nodes `root root` with mode 0600, `build_info=…` and `result=OK`. Send the output to the fingerprint agent. If a hash differs, stop.

**Step 3 · Sensor under TrustZone.** This is the first step that switches L9C on. **HOLD until package P explicitly clears L9C power in writing, with a linked assessment of BOB margin and shared loads.** Missing or inconclusive evidence keeps this step blocked. Steps 1 and 2 must leave L9C off. Keep cameras closed for the first run.

```
modprobe fpc1264_tee && ./oneli-fp-probe --sensor-info; cat /sys/devices/platform/fingerprint/power_state; dmesg | tail -30
```

Pass: status 0 for init, OTP and sleep, `result=OK`, then `off`. The power button still works.

**Step 4 · Enrolment test.** Needs the ported client and **separate approval for the RPMB write**. That approval must also cover Android: Gatekeeper state is shared with the stock system, and nobody has tested what happens to it after switching back. Enrol one finger through `fprintd-enroll`. No PAM changes.

**Step 5 · Rejection gate, with `fprintd-verify` only.**

| Test | Attempts | Required |
|---|---|---|
| Owner's nine other fingers | 10 each, 90 total | 0 accepted |
| At least two other people, five fingers each | 10 each, 100 total | 0 accepted |
| No finger, cloth, wet or partial touch | 20 | 0 accepted |
| Enrolled finger | 50 | At least 45 accepted |
| Repeat 10 wrong and 10 right after a daemon restart, a reboot and a cold start | 60 | 0 wrong accepted |
| Database file missing or damaged (on a copy) | 5 | Refused, password works |

**One wrong acceptance ends the work.** Zero in 190 wrong-finger attempts only shows a false-accept rate below about 1.6 % at 95 % confidence. FPC's own rate for this TA is unknown.

**Step 6 · KDE, one at a time, each with a root shell open and a tested rollback.**

1. **Screen unlock** first. Debian 13's kscreenlocker 6.3.5 already ships a separate `kde-fingerprint` PAM service, so the password service can stay as it is.
2. **sudo**, with password fallback. Check that SSH sessions still ask for the password.
3. **SDDM login** last, and optional. SDDM has no parallel fingerprint prompt, and a fingerprint login does not unlock KWallet. Recommendation: password for the first login after boot.

Do not enable `pam-auth-update --enable fprintd`, because it changes every service at once. Use OpenDuo's limits as the model: password after a restart and after 72 hours, a 30 s pause after 5 misses, password after 20.

**Rollback.** `systemctl mask --now fprintd`, remove the PAM lines, `rmmod fpc1264_tee qseecomtee`, flash the previous image. RPMB state from step 4 remains.

## 7. Passkeys (WebAuthn/FIDO2)

Separate from fingerprint login. A fingerprint only confirms the user. A passkey also needs a provider to hold the private key.

- **Linux browsers still have no standard interface for a built-in passkey provider.** [credentialsd](https://github.com/linux-credentials) is the cross-desktop effort. Its TPM-backed provider is planned, not available.
- [kpasskey](https://github.com/Tojori/kpasskey) is the closest KDE fit: a virtual security key that confirms the user through polkit and PAM, so `pam_fprintd` would work. It calls itself a prototype and stores keys in KWallet, not in hardware.
- No supported way to keep passkeys in Oneli's TrustZone was found. The FPC TA's own FIDO commands are undocumented and must not be used.

**Recommendation:** use a hardware security key or an established password manager now. Review credentialsd after step 6.

## 8. Supplementary source review

All four discussions were read in full on 22 December.

| Source | What it adds | Effect here |
|---|---|---|
| [liuqin kernel PR #7](https://github.com/yzddmr6/linux-sm8450-liuqin/pull/7) (closed; its work was merged through #8) | The reviewer objected to releasing GPIO36–39 and enabling SPI10, and suspected that of causing the boot failures and memory corruption reported there. The cause was never proven. | Confirms our GPIO-only choice |
| Same, final version | Requires `CAP_SYS_ADMIN` on the client device too, not only the supplicant device. Never accepted on a device in that form. | Our 0001 gates only the supplicant device. The client relies on the root-only node. Decide before step 4 which service account may use it |
| [liuqin kernel PR #8](https://github.com/yzddmr6/linux-sm8450-liuqin/pull/8) (merged) | Unlock, wrong-finger rejection and login after reboot passed on one tablet. **An earlier fingerprint kernel reset without a panic trace, cause unresolved.** | Another reason not to mix this kit into cold isolation. Step 1 keeps the modules unloaded |
| [liuqin userspace PR #11](https://github.com/yzddmr6/xiaomipad-6pro-mainline/pull/11) (closed) | The reviewer asked whether Gatekeeper/RPMB writes could damage a co-installed Android, and objected to a polkit rule that allowed one user without a password. No written answer appears there. | Added to the step 4 approval. Do not copy that polkit rule |
| [perpetua #240](https://github.com/denialwm/linux-perpetua/issues/240) (closed) | Plans a different interface (`fpc-qsee`, `/dev/qseecom_app`) for the same tablet. Confirms split ELF64 loading, 4 MiB image alignment and an RPMB listener (0x2000) for Keymaster. | 0002 covers ELF64. 0001 over-allocates to reach 4 MiB alignment: about 6.5 MiB contiguous for our 2.5 MB TA. The interface is still not settled, so ours stays out of the default build |
| [samcday/linux PR #23](https://github.com/samcday/linux/pull/23) (branch read) | Pixel 3a: fingerprint setup succeeded, then the loader stalled and the watchdog reset the phone. Reusing one memory pool stopped it. It also wipes each command buffer. | **Our 0001 had the old behaviour. Backported as 0005.** [INFERRED] It may be related to the liuqin reset; nothing proves it |
| Same | Range checks and single-file TA loading | Not taken. Our TA is split and the checks matter mainly for 32-bit SCM calls. Take them if 0001 is refreshed |
| [SM8450 issue #57](https://github.com/omnipha/linux-qualcomm-sm8450/issues/57) (search extract only) | Gatekeeper token creation fails with −30 when no RPMB listener runs | Confirms that enrolment cannot avoid RPMB |

## 9. Open questions

1. Exact FPC part number (schematic search or step 2).
2. Does `fpctzapp64` accept the shared command set?
3. Does Oneli's Keymaster accept liuqin's Gatekeeper sequence? Stock also runs a KeyMint service.
4. GPIO40/42: no conflict with the camera patches. Still to confirm against the panel work.
5. L9C/BOB margin: section 5, for the power agent.

**Limits.** Findings about other projects come from their repositories and discussions, not from tests here. Power figures are device tree requests and register-grid arithmetic. Nothing was measured.
