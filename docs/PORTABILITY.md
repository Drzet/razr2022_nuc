# Resume on another host

Start from [Drzet/razr2022_nuc](https://github.com/Drzet/razr2022_nuc) main, read AGENTS.md, STATUS, WORKFLOW and NEXT_TASKS and retain that commit ID. No Acer paths, chat uploads, Android device or existing local checkout are needed for the current offline assessment. Do not copy ADB keys between machines. Use a private directory outside the repository for stock data.

## Coordinator restart on Raspberry Pi 5

Read the current queue and status first. Check boot 5, USB 3 and Userspace 4 for existing activity and compare branch heads, canonical handoffs and Actions before sending anything. The direct QEMU milestone follows Round 53. If it is already assigned, let Boot continue. If finished, verify the evidence against the queue and accept or return only specific gaps. If a chat is inaccessible, use GitHub for progress and avoid duplicate dispatch. See [milestone ownership](WORKFLOW.md#milestone-ownership).

Use GitHub Actions for builds and emulation. The Pi is the coordination host. Skip the recovery kit and x86-64 tools below for coordination. No phone connection or firmware is needed.

Local schedules do not transfer. Ensure only one coordinator is active. On resumption restore a single 15-minute check in the new coordinator chat. Check usage first and defer for usage only at an observed 6% or less remaining in either window. Never spend reset credits. Monitor for completed milestones and external blockers, avoid duplicate work and notify only on material changes. Stop on completion or owner request. Keep handset operations on hold.

## Recovery kit

Linux with Python 3.11+ and standard library, HTTPS access and at least 6 GiB free. From the repository root, use a fresh work directory.

```sh
python3 tests/test_oneli_recovery.py
work="$(mktemp -d "$HOME/oneli.XXXXXXXX")"
echo "$work"
python3 scripts/oneli_recovery.py --download "$work/cache" --extract "$work/stock" > "$work/inventory.json"
```

The downloader uses the project's [public stock source](https://github.com/Drzet/razr2022_nuc/blob/c0a2ae91156f14d9000c9a159cd3178fd31fbb0b/docs/vpu/2026-10-11-public-stock-reference-manifest.md). Rerun with the same cache after interruption. It checks size and SHA-256 before parsing. If a partial fails its final hash, quarantine it and start in a fresh cache. If the mirror disappears, use a separately retained **identical** archive. No silent firmware substitution. Stock data remains external to GitHub. Preserve a private copy of the validated ZIP if availability without the mirror matters.

For a previously acquired archive or an offline audit, use its actual path. Extraction is optional and will refuse an existing destination.

```sh
python3 scripts/oneli_recovery.py --archive "$work/cache/"*.zip > "$work/recheck.json"
cmp "$work/inventory.json" "$work/recheck.json"
cmp "$work/inventory.json" docs/boot/evidence/round47-inventory.json
python3 scripts/oneli_vbmeta.py "$work/cache/"*.zip
```

The audit reads all ZIP entries, checks ZIP CRC and both XML flash lists against member MD5s, records SHA-256 for each member and checks the three AVB payload hashes, GPT and XML pins. The script never invokes Android tools or executes the recipes. See [decision and limits](RECOVERY.md).

## Repeat the host overlay test

Use the GitHub connector to download [kernel delivery 16652458123](https://github.com/Drzet/razr2022_nuc/actions/runs/49056142671/artifacts/16652458123) and [host tools 16650735834](https://github.com/Drzet/razr2022_nuc/actions/runs/49053533671/artifacts/16650735834) as kernel.zip and tools.zip in the private work directory. On x86-64 Linux, verify archives before extracting executables. The optional GitHub CLI alternative uses an authenticated session with Actions read access.

```sh
set -eu
fetch_artifact() {
    gh api "repos/Drzet/razr2022_nuc/actions/artifacts/$1/zip" > "$work/$2.zip"
}
fetch_artifact 16652458123 kernel
fetch_artifact 16650735834 tools
echo "a4231e635c71232791d3898369442ffb40e17b35aef7beb5f809d9ee183ec279  $work/kernel.zip" | sha256sum -c -
echo "f3de63821f1cfea68906990ed92c44e6227bb352565cd30ded077d88da349d1d  $work/tools.zip" | sha256sum -c -
unzip -p "$work/kernel.zip" release/sm8475-motorola-oneli.dtb > "$work/native.dtb"
unzip -p "$work/tools.zip" oneli-firmware-check.pyz > "$work/check.pyz"
unzip -p "$work/check.pyz" dtc/fdtoverlay > "$work/fdtoverlay"
chmod 700 "$work/fdtoverlay"
python3 scripts/oneli_native_check.py "$work/stock" "$work/native.dtb" "$work/fdtoverlay"
```

Expected results are a matching positive stock control, the specific missing-symbols rejection on native and a positive path marker. The December run used the identical DTB extracted from the pinned Image at byte 26,116,096 for 108,326 bytes. The script requires the DTB digest before testing.

Repeat the memory coverage check with the same native DTB. From a Git checkout of this repository, fetch the immutable parser from the Boot branch. The script verifies its SHA-256 before importing it.

```sh
git fetch origin razr/boot
git show f41dea7d71c1b78aed882f063584025e94bc3b7b:tests/scripts/check-oneli-dtb.py > "$work/parser.py"
python3 scripts/oneli_reservations.py "$work/parser.py" "$work/native.dtb" > "$work/spans.json"
cmp "$work/spans.json" docs/boot/evidence/round47-spans.json
```

### Source fallback after CI expiry

Artifacts are caches. GitHub currently lists expiry on 13 March 2027 for those two packages and the optional replay bundle. For a fresh build of the comparison inputs use a Linux build host with Git, make, GCC, ARM64 cross compiler, flex, bison, libssl-dev, libelf-dev and bc. Source pins are independent of Actions retention.

```sh
git clone --filter=blob:none --no-checkout https://github.com/Drzet/linux.git "$work/kernel"
git -C "$work/kernel" checkout --detach 87a3382fb72119e68536469e615ea9bc8d94f3e0
git clone https://github.com/dgibson/dtc.git "$work/dtc"
git -C "$work/dtc" checkout --detach 2d10aa2afe35527728db30b35ec491ecb6959e5c
make -C "$work/dtc" STATIC_BUILD=1 NO_PYTHON=1 fdtoverlay
make -C "$work/kernel" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- defconfig
make -C "$work/kernel" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- qcom/sm8475-motorola-oneli.dtb
python3 scripts/oneli_native_check.py "$work/stock" "$work/kernel/arch/arm64/boot/dts/qcom/sm8475-motorola-oneli.dtb" "$work/dtc/fdtoverlay"
```

This source-only route was not rerun here. If the generated DTB differs, stop and compare with the [diagnostic producer flags and reduced configuration](https://github.com/Drzet/razr2022_nuc/blob/f41dea7d71c1b78aed882f063584025e94bc3b7b/.github/workflows/boot-oneli-usb2diag.yml) and [native build](https://github.com/Drzet/razr2022_nuc/blob/749d4adb668eebbef467bf473b148c7db19f88fd/.github/workflows/boot-oneli-pi-native-r39.yml). Never silently relax pins. Only the DTB and fdtoverlay are needed, not the historical kernel or a private Android template.

## Optional Test 9 historical check

This is provenance only. It never writes a boot image. From the same shell, with CPython 3.12 and liblz4 1.9.4, use the [Round 43 bundle](https://github.com/Drzet/razr2022_nuc/actions/runs/49091475378/artifacts/16666662193).

```sh
fetch_artifact 16666662193 replay
echo "acc456f045165b82149bb82f04cebce467f51f36103ec18d9649162481ec8569  $work/replay.zip" | sha256sum -c -
unzip -p "$work/replay.zip" oneli-native-r43.pyz > "$work/replay.pyz"
python3 scripts/oneli_replay_test9.py "$work/stock/boot.img" "$work/replay.pyz"
```

The [newc recipe](boot/evidence/test9-newc.json) stores only ordered names and numeric archive metadata. It recovers the stock build property from the verified generic ramdisk and obtains Linux and PID 1 from the verified bundle. No private Test 5 template is needed. The tested in-memory digest is `7174ac15a9135c1942c5e62305c85deefdf833d8e577aef262f294d220078202`.

[Packaging source](https://github.com/Drzet/razr2022_nuc/tree/f41dea7d71c1b78aed882f063584025e94bc3b7b/scripts) and [PID 1 source](https://github.com/Drzet/razr2022_nuc/tree/34738cd0963c9adb653ed0d96f08b5f31605cdd9) remain on GitHub. Exact historical replay requires the original bundle hash. A later source rebuild may differ. Historical unsigned images, stock firmware, raw USB logs and private phone data are not stored in Git. None is required as a local input to start the new work.
