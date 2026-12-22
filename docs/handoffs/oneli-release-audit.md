# Release audit · package R · 22 December 2026

**The producer download is no longer needed.** `kernel.config` and `Module.symvers` were rebuilt from source and match the recorded hashes byte for byte. A clean host now builds a release image, a rescue twin and a base Debian that pass the offline checks. **Nothing was started on the phone.** Alpha stays blocked on the owner items below.

Base dbb9b9d86a. Branch `claude/release-audit`. Everything is in [tools/native-shell/optional/release-audit](../../tools/native-shell/optional/release-audit/). Default build, shared scripts and `init.c` (blob c14c1cfd, PID 1 guard) are unchanged. [Procedures](../../tools/native-shell/optional/release-audit/PROCEDURES.md) for build, upgrade, way back, rescue and clean installation.

## Evidence

[Run 51182630665](https://github.com/Drzet/razr2022_nuc/actions/runs/51182630665) at 18027fa2, five jobs passed.

| Check | Result |
|---|---|
| `kernel.config` | Ten configuration steps from arm64 defconfig replayed, every recorded hash met, in the workspace and on a hosted runner. Final ac906b42… |
| `Module.symvers` | Full Image and modules rebuild of 6ae44419 in the workspace: 78a233db…, identical |
| Original ZIP 17211909316 | Downloaded in CI, all entries verified, config, symbols and release identical to the repository copies. Live expiry 18 March 2027 |
| Iris qualification without the download | Passed. `qcom-iris.ko` ed1bef7b…, the same hash as the [21 December record](oneli-iris.md) |
| Release image `oneli-a1`, `RELEASE=1` | ffc904174f0dc9e0999e551b08c818e017514afdb64634155ce8e15b24455f80, stamp ca8d8c62…, [artifact 17602111118](https://github.com/Drzet/razr2022_nuc/actions/runs/51182630665/artifacts/17602111118) |
| Rescue twin, lab profile | fb9f4463a1d6a61c1cbd0b592be0fd3763fef075f835c64e3315c57575c96a11, same kernel, [artifact 17599894408](https://github.com/Drzet/razr2022_nuc/actions/runs/51182630665/artifacts/17599894408) |
| Base Debian 13 for ARM64 | Built natively, 164 packages, no keys, accounts, identity or empty password |
| Host tests | 16 offline tests. `route-check` against real WireGuard in four namespaces, including the 21 December loop |

Publication review of `kernel.config`: generated from GPL source, no paths, names, keys or command line. Only the compiler version identifies the build host. Substitutions in the replay: Rust and pahole version answers and one link probe. No Rust code is built. The release image was built once, so bit-for-bit repetition is not shown. The Debian tarball differs between runs.

## Findings

1. **`deb-setup` leaves root without a password on the USB serial login of Debian**, so the installed system probably has it too (not read from the phone). `RELEASE=1` closes only the ramdisk. Fix: `integration/deb-setup-release-login.patch`.
2. **The way back can lose modules.** All lab builds share one kernel name. `oneli-up` deletes a set that does not match the started image, reproduced with its own code. Releases get their own name, so old and new sets coexist.
3. **Wi-Fi firmware instructions no longer work.** linux-firmware replaced the qualified pair in tag 20260410 and again on 15 December. `deb-wifi-b` correctly refuses it. `stage-firmware.sh` pins 20250917.
4. **A firmware-atheros upgrade can switch Wi-Fi off**, because the changed board bundle no longer matches the backup. `wifi-b-check` detects it, the procedure has the remedy.
5. `deb-wifi-b` reports success when the stock firmware is not mounted, leaving DSP, GPU and video firmware unlinked. It also discards the tested drop-ins. Fix: `integration/deb-wifi-b-safe-install.patch`, with `REMOVE=1`.
6. GPU and Bluetooth firmware are redistributable with their licence texts, pinned to linux-firmware 20261124. Bluetooth is 00680, as recorded for image #3.
7. BusyBox had a single source, and one CI build failed on a download. `build-release.sh` fetches first and falls back to Ubuntu's identical file.

## Tag coverage

`ref-coverage.py`: 210 documented commits, 9 without main or a tag. f41dea7d and 749d4adb are covered. These five tags protect everything main cites, verified in a scratch clone. The other two are held by the camera and fingerprint branches. Keep all active branches.

```bash
git fetch --prune --tags origin
git tag archive/sol/oneli-wifi-kit 8dfc1913cbb9481b265624bcd60cc38159414914
git tag archive/sol/oneli-wifi-analysis 88bb9b91b30d5b48d099917dc4862ecec8322599
git tag archive/astra/oneli-acceleration-status-4af0719 6eeaafbe423a302c176ed25b4f68e297a4dc7e03
git tag archive/docs/oneli-hardware-status-2026-12-19 a1cee053ad0984a3c65dde7823ea830eb3462973
git tag archive/claude/oneli-fingerprint-9a34618 9a3461843da956977bd361db2af9f8e2507e3f9a
git push origin archive/sol/oneli-wifi-kit archive/sol/oneli-wifi-analysis archive/astra/oneli-acceleration-status-4af0719 archive/docs/oneli-hardware-status-2026-12-19 archive/claude/oneli-fingerprint-9a34618
```

In Drzet/linux the build pin 6ae44419 hangs on the branch `razr/oneli-dp-boot` alone. The replay also needs `razr/boot`, `oneli-usb2-diag`, `oneli-fdt-adapter-native` and `oneli-n1`. Tag them or keep them.

## For Astra

- Apply the four diffs in `integration/` separately. `oneli-iris-local-producer.patch` goes on top of [PR 25](https://github.com/Drzet/razr2022_nuc/pull/25). Its trigger changes read correctly. Manual dispatch still needs a check after merge.
- Issue #13 can close: the 12 October QEMU run passed, per [the accepted record](../../configs/accepted-integration-2026-10-12.json). Its artifacts are no longer available.
- Shared resources: firmware search path with Iris, camera and GPU. No DTS, clock or power change.
- Dock MAC redacted, tracked Python cache removed, ignore rules added. History unchanged.

## For the owner, before alpha

1. Second verified copy of the stock package and partition backups. The only known one is on Lynx.
2. Choose a licence. The repository is public without one.
3. Push the tags above.
4. One supervised start of the candidate **from RAM** with `fastboot boot`, after installing its modules beside the current ones. Pass: Debian starts, `modules: full set kept`, and dock, keyboard, Wi-Fi and `route-check` work. Then one start of the rescue twin. Any failure: power off and start normally, boot_a is untouched.
5. Clean installation needs a phone that may be erased. Still untested, as are KDE from the new base, IPv6 and DNS in a tunnel, and 2.4 GHz.

Rollback of this branch: remove the directory and its workflow. Nothing else depends on them.
