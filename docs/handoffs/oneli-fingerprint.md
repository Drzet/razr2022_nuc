# Fingerprint · 22 December 2026 · FPC sensor, supported route found, not yet proven on Oneli

**Decision.** Motorola's stock software drives an **FPC (Fingerprint Cards)** sensor, not Goodix. Matching runs in the signed trusted application (TA) `fpctzapp64`. Working Linux support for this kind of TA exists on the same SoC (Xiaomi Pad 6 Pro, SM8475), including rejection of a non-enrolled finger. No custom matcher is needed and none is proposed.

**Remaining blocker.** Linux has never spoken to Oneli's own TA. Until that works and rejection is measured here, enrolment, KDE login, screen unlock and sudo stay untouched. Passwords remain the only login.

- Branch `claude/oneli-fingerprint`, based on main `ffad8f70`. Listed by Astra in [PR #24](https://github.com/Drzet/razr2022_nuc/pull/24) as separate work. The default build is unchanged.
- Changed paths: `tools/fingerprint/`, two `oneli-fingerprint-*` workflows, `docs/evidence/`, this file.
- Tested at `9a346184`: [build and checks](https://github.com/Drzet/razr2022_nuc/actions/runs/51074921761), [stock inventory](https://github.com/Drzet/razr2022_nuc/actions/runs/51074921556). No handset was used.
- **Stop condition.** Offline work ends here. Next is Astra's review of the shared DTS patch, then owner step 1 below, after cold isolation.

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
| `patches/0004` | Oneli DT node and L9C. **Shared DTS: needs Astra's review** | DTB builds, reserved GPIO ranges confirmed in the output |
| `options.sh` | Selects all four for an optional build | Applies on the default stack here and on Astra's `3b351ed` |
| `oneli-fp-probe.c` | Two diagnostic modes. Contains no enrol, match, database, Keymaster or RPMB command | Mock test confirms the exact command sequence |
| `fpctzapp64.sha256`, `60-…rules`, `oneli-fp-modprobe.conf` | TA identity, root-only nodes, no automatic loading | Hashes match October. Rules and blacklist not tested on a device |

Artifact [17556100814](https://github.com/Drzet/razr2022_nuc/actions/runs/51074921761/artifacts/17556100814), kept 90 days. Probe SHA-256 `491c8c51aded203f8ccbd9eb63a47609851da6cdc548173103657ac75df68124`. **Do not install its `.ko` or DTB files**: they come from a reduced CI config and will not match a lab kernel. The probe is static and usable.

**Not built:** the Oneli port of liuqin's enrol/match client and the libfprint driver. They depend on the replies from step 2. liuqin's driver targets libfprint-TOD 1.95.1, while Debian 13 has 1.94.9 without TOD, so OpenDuo's packaging is the better base there. Check licences before mixing: liuqin's client is BSD-2-Clause and its driver LGPL-2.1+, OpenDuo is GPL-3.0+.

## 5. Owner validation plan

Do not start during cold isolation. Each step needs owner approval. Stop at the first failure, and keep the current image as fallback.

**Step 1 · Kernel only.** Build on the lab host after Astra's review:

```
cd ~/oneli/razr2022_nuc && git fetch -q origin && git worktree add ~/oneli/fp-build origin/astra/coordination-20261222 && cd ~/oneli/fp-build && git checkout origin/claude/oneli-fingerprint -- tools/fingerprint && ( . tools/fingerprint/options.sh && bash tools/native-shell/build-combined.sh )
```

**Before the first boot**, copy `oneli-fp-modprobe.conf` to `/etc/modprobe.d/` and `60-oneli-fingerprint.rules` to `/etc/udev/rules.d/` on the phone. Then flash and push modules the usual way.
Pass: starts match the unchanged control, and dock, Wi-Fi, Bluetooth, short power press and 5 s power-off all still work. `lsmod | grep -E 'qseecomtee|fpc1264'` prints nothing.

**Step 2 · TA only, sensor off.** With `fpctzapp64.sha256` and the probe in the current folder, as root:

```
P=$PWD; cd /mnt/fw/image && sha256sum -c $P/fpctzapp64.sha256 && cd $P && ls -L "$(cat /sys/module/firmware_class/parameters/path)/fpctzapp64.mdt" && modprobe qseecomtee && ls -l /dev/tee* && ./oneli-fp-probe --build-info
```

Pass: nine `OK` lines, all nodes `root root` with mode 0600, `build_info=…` and `result=OK`. Send the output to the fingerprint agent. If a hash differs, stop.

**Step 3 · Sensor under TrustZone.**

```
modprobe fpc1264_tee && ./oneli-fp-probe --sensor-info; cat /sys/devices/platform/fingerprint/power_state; dmesg | tail -30
```

Pass: status 0 for init, OTP and sleep, `result=OK`, then `off`. The power button still works.

**Step 4 · Enrolment test.** Needs the ported client and **separate approval for the RPMB write**. Enrol one finger through `fprintd-enroll`. No PAM changes.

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

## 6. Passkeys (WebAuthn/FIDO2)

Separate from fingerprint login. A fingerprint only confirms the user. A passkey also needs a provider to hold the private key.

- **Linux browsers still have no standard interface for a built-in passkey provider.** [credentialsd](https://github.com/linux-credentials) is the cross-desktop effort. Its TPM-backed provider is planned, not available.
- [kpasskey](https://github.com/Tojori/kpasskey) is the closest KDE fit: a virtual security key that confirms the user through polkit and PAM, so `pam_fprintd` would work. It calls itself a prototype and stores keys in KWallet, not in hardware.
- No supported way to keep passkeys in Oneli's TrustZone was found. The FPC TA's own FIDO commands are undocumented and must not be used.

**Recommendation:** use a hardware security key or an established password manager now. Review credentialsd after step 6.

## 7. Open questions

1. Exact FPC part number (schematic search or step 2).
2. Does `fpctzapp64` accept the shared command set?
3. Does Oneli's Keymaster accept liuqin's Gatekeeper sequence? Stock also runs a KeyMint service.
4. GPIO40/42 and L9C: confirm no conflict with the panel and camera work.
5. BOB's configured 3.32 V minimum leaves little headroom above the 3.3 V sensor supply.

**Limits.** Findings about other projects come from their repositories. GitHub's web pages for liuqin PRs #7, #8 and #11 and [perpetua #240](https://github.com/denialwm/linux-perpetua/issues/240) could not be opened, so review comments there are unread. Issue #240 discusses this same interface and should be read before step 2.
