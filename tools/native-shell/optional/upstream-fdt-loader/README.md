# Oneli pre-kernel FDT handoff: actual QEMU proof of concept

**Emulator only. Not a phone boot image. Do not flash or run on Oneli.**
This uses a synthetic Motorola-shaped FDT and an emulated ARM virt machine.
The ARM64 stub has PL011 MMIO diagnostics hard-coded specifically for QEMU.
No handset, active repository branch, boot partition or system package installation was changed.

## Result on 1 Jan 2027
QEMU 10.0.13 (Debian), GCC cross compiler 14.2.0, DTC 1.7.2.
The supplied stock FDT is synthetic, not proprietary firmware or a snapshot from the actual phone.
The target is a byte-unchanged public Debian 6.12.117+deb13-arm64 installer Image, SHA-256 0c57da85c644612106cba32d3528151c73b752ad72eb0f20b898f677406e5e65.
The first 2 MiB of the outer Image is the freestanding prefix. It invokes the exact existing adapter headers unchanged, commits the output into prefix RAM, retires the old synthetic RNG seed, reserves the prefix in the published FDT, then branches to the inner Image with standard x0 pointer and x1–x3 zero.
The inner file is copied byte-for-byte and padded to the declared runtime footprint. No ELF relocations remain.

Positive: status 1, successful Linux boot to initrd, preserved command line, template marker, fixed no-map exclusions, both ordinary prefix/source reservations, 4 MiB dynamic CMA, entropy ownership transfer witness and powerdown exit=0. Wrong board ID negative: status 4, no inner entry, timeout exit=124. The local test procedure retains synthetic emulator logs locally; do not commit logs or any real device input.
An earlier run hit an alignment fault; compiling all freestanding routines with -mstrict-align fixed it. Linux's own adapter formerly ran with MMU setup, unlike this prefix.
The template's dummy serial alias intentionally satisfies the existing adapter contract; QEMU's real UART is selected using console=ttyAMA0. The alias warning is expected in this synthetic fixture. The initial RWX ELF is a flat boot prefix, not mapped as a Linux user process.

## Reproduction (isolated Debian trixie amd64; no root or device)
The checked-in source does not include the Debian packages, kernel or any bootable handset file. Extract the public tools into sysroot, then execute reproduce-qemu.sh in a separate local scratch copy. The exact package commands used:
```sh
mkdir -p apt/lists/partial apt/cache/archives/partial sysroot
printf 'deb https://deb.debian.org/debian trixie main\n' > apt/sources.list
opts=(-o Dir::Etc::sourcelist="$PWD/apt/sources.list" -o Dir::Etc::sourceparts="-" -o Dir::State::lists="$PWD/apt/lists" -o Dir::Cache="$PWD/apt/cache" -o Debug::NoLocking=1 -o APT::Architectures::=amd64 -o APT::Architectures::=arm64)
apt-get "${opts[@]}" update
apt-get "${opts[@]}" -y --download-only --no-install-recommends install qemu-system-arm gcc-aarch64-linux-gnu binutils-aarch64-linux-gnu device-tree-compiler
apt-get "${opts[@]}" download busybox-static:arm64 libc6-dev-arm64-cross linux-libc-dev-arm64-cross
for deb in apt/cache/archives/*.deb ./*.deb; do dpkg-deb -x "$deb" sysroot; done
curl -fL https://deb.debian.org/debian/dists/trixie/main/installer-arm64/current/images/netboot/debian-installer/arm64/linux -o debian-installer-linux
bash reproduce-qemu.sh
```
The public current installer URL can change. The script refuses a different kernel digest. Versions must be obtained from an appropriate Debian archive if the packages rotate.

## Source and licences
- Retained adapter headers from Drzet/linux oneli/margay3, paths arch/arm64/kernel/pi/oneli-fdt-test.h and oneli-fdt-status.h (GPL-2.0-or-later). Exact SHA-256 8d0ad56538e75f740a986145092fb456a0821cb22076892fd220b7ce96641234 and ed790fce6fbb1771b4f6b8f998c1bc0bcb58a4cc8fb08ed92fb55c6c1c73b21a. No change to either. Original source and attribution retained.
- libfdt from https://github.com/dgibson/dtc tag v1.7.2, commit 2d10aa2afe35527728db30b35ec491ecb6959e5c. Retains upstream source notices and licence files.
- New emulator harness by upstream (AI-assisted): src/shim.c, src/entry.S, src/link.ld, prepare.py, stock.dts, run-build.sh, reproduce-qemu.sh are GPL-2.0-or-later. README.md, SHA256SUMS, .gitignore: GPL-2.0-or-later text. Each libfdt source/header carries its original dual GPL-2.0-or-later OR BSD-2-Clause SPDX identifier; src/dtc/README.license, src/dtc/GPL and src/dtc/BSD-2-Clause reproduce the public upstream licence notices.
- ARM64 boot interface: https://docs.kernel.org/arch/arm64/booting.html

## What remains
This proves the pre-kernel relocation of adapter execution and actual standard Linux entry, not the Motorola ABL's real memory placement, CPU/cache state, FDT backing, initrd coordinates, reserved memory on the physical phone, or existing Oneli peripheral drivers.
No QEMU boot of an actual current Oneli kernel was claimed. This is a raw ARM64 Image in QEMU, not a Motorola Android v4 image. A later hardware-oriented adaptation must remove all emulator MMIO, observe the actual ABL contract, compare the known native board tree and use a coordinator-approved RAM-only test. No privilege or firmware security changes are part of the proposal.

## Fixture correction (issue #177)

QEMU 8.2 can omit `serial0` (coordinator reproduced status 6/site 9). `template_alias.py` now emits the synthetic root alias even if the aliases property or node is absent, retains exactly the old transformation for the known QEMU 10 spelling, and fails clearly for ambiguous input. The adapter, kernel and boot protocol are unchanged. `DTC=/path/to/dtc python3 test-serial0.py` tested the existing, missing-property and missing-node cases (DTC compile/round trip), malformed cases, and the actual prepare.py entry point with inert synthetic input. No fresh QEMU 8.2 full kernel boot was performed. The high-placement check retains its exact original known wrapped-image hash: altered QEMU layouts require a separate digest review, not weakening of the pin. New source and test files are GPL-2.0-or-later.
