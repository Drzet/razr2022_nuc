# Userspace · N1 private compiler reproduction review · conditional offline route; packaging HOLD

Assignment `6f54f2df893082d9f8611eeb1dd629e27d34a3fd`; branch base `af9c7a008a089aed0ad626a721d08e07349a1307`; unchanged consumer `4d91f0b53259e737e63c89cc44a09580c79a3c3e`. Read AGENTS, NEXT_TASKS, STATUS and [accepted standalone handoff](https://github.com/Drzet/razr2022_nuc/blob/af9c7a008a089aed0ad626a721d08e07349a1307/docs/handoffs/2026-10-11-userspace-debian.md). Docs-only review; no new compiler run, CI dispatch, executable, private input transfer or device access.

## Decision

Prefer **one private reproduction with the exact Ubuntu Noble amd64 cross-toolchain** inside a disposable local Ubuntu 24.04 environment (existing container/chroot/VM, whichever is already available). Do not replace the Debian host's compiler or add Ubuntu packages to Debian. No complete GitHub runner clone, kernel build or private stock input is required. If the accepted digest is reproduced and strict checks pass, carry forward the accepted offline source/static scope. Otherwise treat the Debian hardened executable as a distinct candidate, with its own qualification and explicit coordinator acceptance. A different digest is not evidence of a behavioral failure, but cannot inherit byte identity. No packaging authorization from this review.

## Exact observed CI inputs

[Run 49316801767](https://github.com/Drzet/razr2022_nuc/actions/runs/49316801767), job 151748931682, and [corrected workflow 9e415bb9](https://github.com/Drzet/razr2022_nuc/blob/9e415bb97fed0382adbb19f0bb9074bf8854ba07/.github/workflows/userspace-n1-handset-recovery.yml): SUCCESS. Read the completed job log directly. Ubuntu 24.04.5 LTS, runner image ubuntu-24.04 version 20261129.29.1, [runner software record](https://github.com/actions/runner-images/blob/ubuntu24/20261129.29/images/ubuntu/Ubuntu2404-Readme.md), host libc-bin 2.39-0ubuntu8.12 reported in install log. The CI result is 701648 bytes SHA256 **df91bc6b2fc72da4ec4b1becc479733474271ae0a118b824e315328dfdbd66a7**, static AArch64 ELF64 ET_EXEC. Exact release 7.3.0-rc6-g991ea663ec98. [Retained text 16768236383](https://github.com/Drzet/razr2022_nuc/actions/runs/49316801767/artifacts/16768236383), ZIP SHA256 f0b85fd5d523c5127a20b3f587e777f912264c9e9e818dfc4ad44580ac245368. [Prior recovery](https://github.com/Drzet/razr2022_nuc/blob/d0daa2724c802a4d28dfa08688dbfc11e6f12b1a/docs/handoffs/2026-10-11-userspace-debian.md) and [host evidence 16762503727](https://github.com/Drzet/razr2022_nuc/actions/runs/49308266439/artifacts/16762503727) remain accepted (82 normal + 82 ASan/UBSan tests, eight source hashes). No previous binary was retained; final digest is CI-generated.

These are the **22 packages actually installed** by the accepted CI apt invocation, as recorded in Get/Setting up logs. This is not a complete host dependency lock or a claim that the private host has these packages. Preserve the epochs and Ubuntu revision suffixes; GCC 13.3 alone is insufficient, particularly for the static libc/startup objects and libgcc.

```text
gcc-aarch64-linux-gnu=4:13.2.0-7ubuntu1
cpp-aarch64-linux-gnu=4:13.2.0-7ubuntu1
gcc-13-aarch64-linux-gnu=13.3.0-6ubuntu2~24.04.2cross1
gcc-13-aarch64-linux-gnu-base=13.3.0-6ubuntu2~24.04.2cross1
cpp-13-aarch64-linux-gnu=13.3.0-6ubuntu2~24.04.2cross1
gcc-13-cross-base=13.3.0-6ubuntu2~24.04.2cross1
libgcc-13-dev-arm64-cross=13.3.0-6ubuntu2~24.04.2cross1
binutils-aarch64-linux-gnu=2.42-4ubuntu2.11
libc6-arm64-cross=2.39-0ubuntu8cross1
libc6-dev-arm64-cross=2.39-0ubuntu8cross1
linux-libc-dev-arm64-cross=6.8.0-25.25cross1
gcc-14-cross-base=14.2.0-4ubuntu2~24.04.2cross1
libgcc-s1-arm64-cross=14.2.0-4ubuntu2~24.04.2cross1
libgomp1-arm64-cross=14.2.0-4ubuntu2~24.04.2cross1
libitm1-arm64-cross=14.2.0-4ubuntu2~24.04.2cross1
libatomic1-arm64-cross=14.2.0-4ubuntu2~24.04.2cross1
libasan8-arm64-cross=14.2.0-4ubuntu2~24.04.2cross1
liblsan0-arm64-cross=14.2.0-4ubuntu2~24.04.2cross1
libtsan2-arm64-cross=14.2.0-4ubuntu2~24.04.2cross1
libstdc++6-arm64-cross=14.2.0-4ubuntu2~24.04.2cross1
libubsan1-arm64-cross=14.2.0-4ubuntu2~24.04.2cross1
libhwasan0-arm64-cross=14.2.0-4ubuntu2~24.04.2cross1
```

## Smallest private reproduction procedure (proposed, not executed)

1. Select a clean Ubuntu 24.04 amd64 container/chroot/VM from an official source, pin its image digest or rootfs checksum and record host package manifest. No phone files, credentials, USB, host device nodes or stock firmware are needed. Supply only the existing clean source checkout and text evidence locally. Avoid privileged containers or host mounts beyond the source and private work directory. Use Ubuntu's signed repositories only; no third-party packages or disabled signature checks.
2. [Canonical snapshot service](https://snapshot.ubuntu.com/) documents `apt-get --snapshot` on Noble and UTC snapshot IDs. [INFERRED] `20261214T150422Z` is the first candidate snapshot because the successful CI apt index refresh began then. Exact snapshot availability/package closure has NOT been queried from the coordinator host. Save the above package pins as `packages.txt` in a disposable environment. As root **inside that environment only**, update, simulate, and verify the requested versions before installing:

```sh
apt-get --snapshot 20261214T150422Z update
apt-get --snapshot 20261214T150422Z -s install --no-install-recommends $(cat packages.txt)
apt-get --snapshot 20261214T150422Z install -y --no-install-recommends $(cat packages.txt)
```

All version specifications are literal recorded values, not a live latest-version recommendation. Stop if simulation proposes a wrong version or unavailable dependency; never silently relax a pin. If this snapshot is unavailable, select an authenticated nearby snapshot containing the exact versions or use the corresponding signed archive/package index and verified .deb hashes; no untrusted mirrors or unsigned substitute. Record selected snapshot, base identity, signed index provenance, installed package versions and archive SHA256s locally. Pin Python 3 as actually selected (release generator output is deterministic bytes, so verify its output rather than assume CI Python minor), coreutils and inspection tools. Install only needed host tools in the disposable environment from the same snapshot. If the existing local runtime cannot provide Ubuntu isolation, the missing dependency is a private Noble amd64 environment, not the phone; request owner/coordinator selection of an existing compatible environment rather than modifying the host.
3. Capture the actual compiler driver/version and `-v`, `-dumpspecs`, `-print-search-dirs`, `-print-sysroot`, resolved `cc1`, assembler and linker paths, `-print-file-name=libc.a`, `libgcc.a`, `crt1.o`, `crti.o`, `crtn.o`, `crtbeginT.o`, `crtend.o` and their file hashes/package owners. Capture `-###` with the exact compile/link arguments to resolve effective flags and link inputs, including distro defaults; use a private link map only if needed, without changing the accepted command for the hash test. Record compiler/libc/binutils package manifests, host runtime dependencies and resolved file hashes, not merely version banners. Build with a clean environment, no alternate sysroot, CFLAGS/LDFLAGS, GCC_EXEC_PREFIX, COMPILER_PATH, LIBRARY_PATH, CPATH or injected specs. The CI log does not record a complete effective specs dump or native dependency manifest; matching the known package set alone is not proven sufficient.
4. Check out `4d91f0b53259e737e63c89cc44a09580c79a3c3e` detached in a clean private source worktree, verify HEAD and all eight hashes from the accepted artifact's source-sha256.txt (verify artifact digest first), and require no source changes. Generate the exact header from the literal accepted release, not the host uname. Run the actual compile/link commands from the corrected workflow, in separate temporary directories with the same output basenames. No strip, extra stack-protection flag, build ID or extra optimization on the **parity** route: reproduce CI defaults first. The exact existing commands are:

```sh
set -euo pipefail
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
printf '7.3.0-rc6-g991ea663ec98\n' > "$tmp/kernel.release"
python3 userspace/adapter-status/configure-release.py "$tmp/kernel.release" "$tmp"
aarch64-linux-gnu-gcc -std=c11 -Os -Wall -Wextra -Werror -fno-ident -fno-pie -ffunction-sections -fdata-sections -I"$tmp" -c userspace/n1-handset/init.c -o "$tmp/consumer.o"
aarch64-linux-gnu-gcc -static -no-pie -Wl,--gc-sections,--build-id=none -o "$tmp/consumer" "$tmp/consumer.o"
```

5. Before cleanup apply the exact corrected workflow's readelf/nm and Python strict inspection block (from `aarch64-linux-gnu-readelf -h -l -d` through `compile-result.txt`); retain only text evidence in a private `evidence/` directory. Require little-endian AArch64 ELF64 ET_EXEC, no PT_INTERP/DYNAMIC/NEEDED, main present, unused_round42_main absent, RX and RW loads without W+X and non-executable GNU_STACK (prior accepted report). 36-symbol allowlist unchanged; all 17 required interfaces plus __stack_chk_guard and __stack_chk_fail present, no extra imports. Exact release and both NUL-terminated record markers, absence of all three QEMU markers. Compare complete sorted imports with the 33 accepted imports and compare size/hash to the accepted value. Require two clean temporary builds with identical digests, both equal to the CI digest; delete both. Repeat only this cheap local compile/inspect, not broad CI or source tests. Preserve package/tool/header/source/inspection text, digest and commands only; no executable transfer, publication or image assembly. If hashes differ, inspect effective compiler specs, actual resolved target headers/static libraries, startup objects and linker versions first; do not normalize/strip away the difference or weaken tests.

## Alternative: independently qualify the local Debian hardened build

[Coordinator comparison at issuing main](https://github.com/Drzet/razr2022_nuc/blob/6f54f2df893082d9f8611eeb1dd629e27d34a3fd/docs/STATUS.md) reports GCC 14.2: original flags lacked both guard imports; explicit `-fstack-protector-strong` restored them and passed CI-style static/marker checks, but digest differed. Both binaries deleted. [GCC 14.2 documentation](https://gcc.gnu.org/onlinedocs/gcc-14.2.0/gcc/Instrumentation-Options.html) describes the stronger local-array/frame-address protection. [INFERRED] differing default specs/configuration and code generation/static library versions explain why the original invocation is not portable as a byte-reproduction recipe; exact contributing differences have not been isolated. The source is unchanged. Main records neither exact Debian package revisions nor the local digest/size/commands beyond the stated flag change. No direct access to coordinator's local tools; no guess about Debian libc or binutils version.

Under a distinct-candidate decision, use the already installed Debian cross compiler, with **only** `-fstack-protector-strong` added to the original compile flags (and the original link command). Pin the full actual version, package ownership and SHA256s for compiler, cc1, binutils, sysroot libc/header packages, libgcc and startup objects as above; record Debian package manifest with `dpkg-query -W`, actual driver and specs and exact effective commands. If a different invocation was used in the historical comparison, reconcile it before proceeding. Use the local comparison's text reports if available and bound to exact source/toolchain; otherwise reproduce two clean temporary builds, require matching distinct digests and all strict inspection gates. Require both guard symbols and inspect application-object disassembly/relocations for actual stack-guard load/check and failure path in protected reader/worker/main functions or inlined equivalents, not just symbols linked into libc. Reject unguarded local build; do not expand the allowlist, disable protection, or substitute source. Record actual sorted imports, ELF program headers, positive/negative markers, both hashes, toolchain pins and compiler diagnostics. A proposed local candidate remains unqualified until these observations are recorded and reviewed.

**Behavioral scope:** existing 82+82 host cases and 454+454 earlier parser/timing cases apply to unchanged source behavior under their tested host configuration. The eight real QEMU guest cases exercised an emulator-only entry point using the core, not the final standalone handset executable. Exact digest parity needs no repeated broad behavioral test for the already accepted static scope. For a distinct code-generation/libc combination, propose one focused offline ARM64 wrapped-fixture run: reuse the exact generated TU and 82 cases from tests/userspace/n1_handset_host.py, but under a separately reviewed disposable compiler/runner adaptation use the pinned Debian cross driver, same relevant optimization/hardening, static link and existing complete --wrap list, then pinned qemu-aarch64 user-mode in an isolated no-device/no-network environment. Confirm wrapper resolution and no real reboot/mount, preserve all named outcomes and version/input hashes. The current Python fixture uses native cc and executes directly, so that adaptation is not already implemented or proven. No initramfs, standalone PID1 execution or full-system QEMU boot is needed for this limited comparison. Reuse accepted sanitizer evidence rather than repeat unrelated tests; address any new warning or failure before acceptance. Wrapped ARM64 behavior is not actual handset behavior nor execution of the exact unwrapped candidate; no automatic promotion from these checks.

## Remaining gates and disposition

Private compiler availability and byte reproduction are OPEN; no verified local package set/digest yet accessible for this review. If exact parity succeeds, submit only source/toolchain/digest/inspection text for coordinator acceptance. If exact packages cannot be obtained or byte parity remains unavailable after the focused check, submit the pinned hardened Debian candidate evidence and bounded ARM64 fixture qualification for a separate acceptance decision. No need to rebuild the retained kernel or repeat successful CI. The two alternatives are not simultaneous assignments.

Preserve all [accepted standalone pre-init/calibration limits](https://github.com/Drzet/razr2022_nuc/blob/af9c7a008a089aed0ad626a721d08e07349a1307/docs/handoffs/2026-10-11-userspace-debian.md) and [Boot audit](https://github.com/Drzet/razr2022_nuc/blob/36bcb5fe00f0399ccecce28d5396d6f2426cc043/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). The coordinator's private-input preflight has accepted static archive/argument inspection for the reviewed composition, not actual loader order, effective live boot arguments, fallback MMC/EFI, SCM/secure firmware writes, reset endpoint or isolation. Before any later assigned packaging, qualify exact private consumer digest, match retained N1 Image and stock A partners, preserve verified combined archive layout and root init precedence, no executable module/alternate init path; independently unpack/verify exact v4 output and manifest only under separate authorization. Hibernation resume before PID1, actual loader handoff, recovery copies/rollback/data safeguards, ordinary Android A return limitation, independent key rescue and separately approved timing calibration remain explicit gates. Do not claim zero persistent writes from static consumer inspection. B untouched.

**STOP.** Docs-only private reproduction review delivered. No source change, new CI, executable publication, private-input transfer, image or initramfs assembly, kernel build, handset operation, merge or promotion. Await coordinator decision on local reproduction or distinct qualification.
