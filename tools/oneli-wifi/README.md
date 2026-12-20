# Oneli offline Wi-Fi comparison kit

Scope: input preparation, conservative candidate inventory, and structured evidence evaluation. Not a live radio driver or activation runner. No system files, kernel parameters, interfaces or network settings are changed. Run as an ordinary user. Keep firmware inputs, manifests and raw device logs outside Git.

## Provenance and controlled variables

- A is owner-local Motorola stock amss20.bin/m3.bin from the same extraction, reported HSP.2.0.c10; the manifest verifies bytes against the local inventory, not their authenticity.
- B is linux-firmware commit e477bd5942f436029cee23a9c4cfec2ea36e38c0, ath11k/WCN6855/hw2.0/nfa765/{amss,m3}.bin, HSP.1.1-04685 IOE. Pinned WHENCE lists the hw2.1 files as links to hw2.0. See https://kernel.googlesource.com/pub/scm/linux/kernel/git/firmware/linux-firmware/+/e477bd5942f436029cee23a9c4cfec2ea36e38c0/WHENCE and the adjacent nfa765/Notice.txt. The latter was not retrievable during offline preparation; do not redistribute firmware.
- Both use the exact same owner-local stock bdwlang.elf.oneli.epa and regdb.bin. Claude note m reports testing the v2 ELF. No change to calibration, Bluetooth, driver settings, kernel or startup.
- Prepare the public checkout on a host with access to linux-firmware, using a fresh directory. Review the pinned Notice.txt locally.

```sh
git clone https://git.kernel.org/pub/scm/linux/kernel/git/firmware/linux-firmware.git inputs/public
git -C inputs/public checkout --detach e477bd5942f436029cee23a9c4cfec2ea36e38c0
```

Place private files in inputs/stock: amss20.bin, m3.bin, bdwlang.elf.oneli.epa, regdb.bin. No symlink inputs. Create and retain manifest locally; the public pair is verified against Git object bytes before SHA-256 is recorded. Keep the same manifest for both profiles.

```sh
python3 kit.py manifest inputs > manifest.json
python3 kit.py prepare inputs manifest.json A
python3 kit.py prepare inputs manifest.json B
```

The default is dry-run. An explicit --stage argument creates only a fresh working directory, containing the chosen pair and identical board/regulatory files. It is not a live selector. Delete the private staging directory after use. Never direct this output at system firmware directories.

## Why staging alone is insufficient

At Drzet/linux commit 6ae444199945eae07c5e3dccec9b9e6ed33e8dd1, core.h's ath11k_core_create_firmware_path selects firmware-name or the compatible-table usecase, except board files. core.c lists five QCOM NFA765-compatible reference boards, not Oneli. fw.c tries firmware-2.bin first, and mhi.c consumes embedded AMSS when present. qmi.c handles embedded M3. drivers/base/firmware_loader/main.c uses custom, release updates, updates, release and base roots. Compressed variants, symlinks, board-2, cached/built-in firmware and loaded modules prevent inferring identity from staging alone. Existing tools/native-shell/wifi-up overwrites the selected pair with stock and activates the interface; do not use it unchanged for the comparison.

```sh
python3 kit.py audit / "$(uname -r)"
```

Pass the actual custom firmware_class path via --custom-path when configured. This read-only inventory is deliberately conservative: any competing candidate or loaded module is ambiguous. It checks common raw/compressed candidate names and broken symlinks, not every possible kernel lookup, cached or built-in firmware. It does not prove actual selection or enforce NetworkManager state. The coordinator must review the actual driver load path and owner-run selection control before approval. Do not disable networking globally; retain wired access.

## Comparison evidence

Use separate clean boots. Owner-controlled procedure only after coordinator approval: confirm preflight, PCIe, MHI, QMI, actual firmware version, interface remains down for 60 s, then observe interface up for at least 10 s before considering optional scan/association/traffic/coexistence. Stop at RDDM, SBL stall, timeout, premature activation or ambiguity. Do not repeatedly reload. Record cleanup honestly. This kit does NOT perform these actions or assert restoration of live driver state.

Record only allow-listed JSON events (see example). Elapsed time is monotonic seconds since experiment start. Use unknown/skipped when not demonstrated; a firmware version indication is not independent proof of matching M3 or board bytes. Never export MAC, SSID, serial, IP, raw dumps or logs.

```sh
python3 kit.py evaluate A example-A.json
python3 kit.py evaluate B example-B.json
python3 -m unittest -v
python3 package.py
```

Examples are synthetic scenarios, not trial results. A reports RDDM after activation; B reports a stable activation with later phases skipped. No claim that this is actual B behavior.
