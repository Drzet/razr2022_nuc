# Userspace · Static fork link and power declaration review · packaging HOLD

Sol direct follow-up to [private descriptor review 641b919ede2034fb606f72d5aeb76b62d76397c4](https://github.com/Drzet/razr2022_nuc/blob/641b919ede2034fb606f72d5aeb76b62d76397c4/docs/handoffs/2026-10-11-userspace-debian.md); original queue 2fd2a9d1 boundaries and main 1e42c0bca5cdaa0c6565356c4ff892c8ff634239 unchanged. Coordinator independently reports 467 matcher passes, exact 3203-byte enabled header SHA fde2639955bd6a50fe011a6592e6b4c6a4e4ec76f9194a0e7a842efa683d8e06, two identical native ARM64 links 716016 bytes SHA256 846c720e4c8777a9bbb7a8180ac5efa7f7990d64ebf370942564bff86c6a9cff, strict final /bin/sh gate FAIL, project object no such string, imports fork. These ARM64 results are coordinator-reported, not independently rehashed here. No private object/executable accessed, copied or built. Reviewed original enabled delta, production init/transport and existing calibration/descriptor verifier. Published source still disabled. No real USB/mount/module/handset activity, no private image assembly, no kernel changes.

## Root cause independently reproduced

Local disposable **x86-64 generic compile-only probes** (not enabled project builds), Debian 13 gcc14.2.0-19, binutils2.44-3, libc6/libc6-dev2.41-12+deb13u3, libc.a SHA256 421b7c3395b35301a4626593b35842849ae1ba43582320383ffbc9790d918515. Same accepted hardening/link flags plus diagnostic -Map and --cref. No probe executed; all temporary probe files removed.

| Probe | Bytes | /bin/sh |
|---|---:|---|
| empty main | 753272 | absent |
| fork() | 769376 | present |
| _Fork() | 753304 | absent |
| snprintf() | 753280 | absent |
| realpath() | 758152 | absent |
| fork()+snprintf() | 773480 | present |
| fork()+realpath() | 778240 | present |

GNU ld archive selection map excerpts (paths shortened):
```text
libc.a(fork.o)              application.o (fork)
libc.a(register-atfork.o)   libc.a(fork.o) (__run_prefork_handlers)
libc.a(iopopen.o)           libc.a(fork.o) (_IO_proc_file_chain_lock)
libc.a(vtables.o)           libc.a(iofputs.o) (__io_vtables)
libc.a(spawn.o)             libc.a(iopopen.o) (__posix_spawn)
libc.a(spawni.o)            libc.a(spawn.o) (__spawni)
libc.a(execve.o)            libc.a(spawni.o) (__execve)
libc.a(execvpe.o)           libc.a(spawni.o) (__execvpex)
```
Defined symbols in fork-only probe include fork, _Fork, _IO_proc_file_chain_lock/unlock/resetlock, _IO_new_proc_open/close, _IO_proc_open/close, popen, __posix_spawn, __spawni, __execve. Source [glibc2.41-11 posix/fork.c](https://sources.debian.org/src/glibc/2.41-11/posix/fork.c) explicitly references the three proc-file-chain lock routines in multithreaded branches; [libio/iopopen.c](https://sources.debian.org/src/glibc/2.41-11/libio/iopopen.c/) defines them in same TU as popen/posix_spawn shell path. Upstream change9f0d2c0ee6c728643fcf9a4879e9f20f5e45ce5f, [2.39 maintenance backport1dcfb9479df400160208ac3d8ab33128d8f1aae5 dated 14 May 2025](https://sourceware.org/pipermail/glibc-cvs/2025q2/088480.html), intended to fix concurrent popen/fork deadlock. Even single-thread runtime branches do not remove strong static relocations. This is an actual retained libc implementation, not a benign data-only false positive. [INFERRED] same chain in Sol's ARM64 libc; exact ARM64 archive/map still needed to independently establish that link.

## Smallest supported correction: unchanged source, previously accepted pinned cross toolchain

Do not remove fork from only descriptor_launch: inherited collect() still needs fork for two bounded read workers. Do not switch all workers to _Fork merely to satisfy strings: GNU libc [documented contract](https://sourceware.org/glibc/manual/2.43/html_node/Creating-a-Process.html) does not reset locks or run atfork handlers, restricts child to async-signal-safe calls; descriptor helper calls realpath, fdopendir, readdir, snprintf and other non-safe functions. vfork shares state and blocks parent, raw clone/syscall or stubbed libc locks would change worker guarantees or bypass supported libc contract. No filtering, stripping strings, verifier exceptions, replacing fork with dummy symbols, suppressing object imports, altered archive surgery or disabling hardening. General glibc2.39 release number alone insufficient because fixes backported.

The narrowest candidate with real project evidence is the already accepted **exact Ubuntu24.04 ARM64 cross toolchain** used in [CI49493881262](https://github.com/Drzet/razr2022_nuc/actions/runs/49493881262), text artifact16857091359. Reopened retained archive locally, SHA256 d1ed5364e837606fc420ef7a62e8bf77878ad272e2ea947f4400509e919fd214 and CRC PASS. Manifest confirms 44 imports including fork, all required imports/guards, unchanged flags, entire retained descriptor helper and 705696-byte disabled output SHA256 0fc3c69ac7dd5c584ecefb55f6bca87fe681317ec22b0010b6c36053d12d2fdf, two identical builds; verifier requires no /bin/sh anywhere. This proves full disabled descriptor TU with inherited fork and retained backend passed original gate on exact earlier cross toolchain. Does NOT prove enabled output or absence of every exec-family symbol in old binary (full defined-symbol listing not retained). Ubuntu package [libc6-arm64-cross](https://packages.ubuntu.com/en/noble/libs/libc6-arm64-cross) exact older base. No host-wide downgrade, no claim all security fixes included; confine old cross archive to isolated one-off private compile, assess age/security applicability and do not use for distributed or general runtime. If coordinator rejects this pinned compiler/libc revision, a separately reviewed updated libc implementation/toolchain that actually passes all checks is required, not a workaround.

Exact package set from accepted text:
```text
gcc-aarch64-linux-gnu 4:13.2.0-7ubuntu1
gcc-13-aarch64-linux-gnu 13.3.0-6ubuntu2~24.04.2cross1
libgcc-13-dev-arm64-cross 13.3.0-6ubuntu2~24.04.2cross1
binutils-aarch64-linux-gnu 2.42-4ubuntu2.12
libc6-arm64-cross 2.39-0ubuntu8cross1
libc6-dev-arm64-cross 2.39-0ubuntu8cross1
linux-libc-dev-arm64-cross 6.8.0-25.25cross1
qemu-user 1:8.2.2+ds-0ubuntu1.20
```
Compiler specs SHA256 6d49bdb2e2c3640a12374c76b8ea244d4ceb61b73cca84abd102cb9b7cc36ba8. Use private local isolated Ubuntu24.04 cross environment on owner machine; verify package source/signatures and exact archive digest, no shared build service. Record actual compiler specs and SHA256 of resolved libc.a; check archive fork.o undefined references and linker map before any enabled artifact approval. A cross compiler is not installed in this review runtime; no private enabled ARM64 test performed. No new enabled digest claimed.

Reproduce compile-only minimal probe in a disposable directory with actual selected compiler:
```sh
printf '#define _GNU_SOURCE\n#include <unistd.h>\nint main(void){return fork()<0;}\n' > fork-probe.c
aarch64-linux-gnu-gcc -std=c11 -Os -Wall -Wextra -Werror -fno-ident -fno-pie -ffunction-sections -fdata-sections -fstack-protector-strong -static -no-pie -Wl,--gc-sections,--build-id=none,-Map,fork-probe.map,--cref -o fork-probe fork-probe.c
aarch64-linux-gnu-nm -u "$(aarch64-linux-gnu-gcc -print-file-name=libc.a)" > libc-undefined.txt
aarch64-linux-gnu-nm --defined-only fork-probe > fork-probe-symbols.txt
```
Do not run probe. Byte-scan and map check; reject /bin/sh, inspect whether iopopen.o/spawn/exec retained, record exact archive/toolchain. Repeat Sol's full private enabled revision with the documented 641b919 fixture adaptations (actual fork gate fake only); normal/sanitizer/wrapped ARM64 278 cases per mode, 467 pure matcher assertions, two static links with original strict verifier including entire binary /bin/sh check, 47-import allowlist, required fork and guard checks. Capture map for each actual private full link using extra diagnostic `-Wl,-Map,<private-text-path>,--cref` and compare with original flags-only link; maps don't change policy. Explicit final defined-symbol audit for fork, popen/_IO_*proc_open, posix_spawn/__spawni, exec* aliases (report exact symbols; no shell/exec implementation admitted merely because unreachable). Require absence of forbidden shell/launch symbols and string, same exact source/identity/ELF checks, repeat hashes and no unwrapped execution. If fails, HOLD; no weakening. Existing matching native 716016 bytes output FAIL remains rejected. No compilation of enabled source on shared service.

## 2mA declaration: not source-backed physical bound

Pinned userspace transport SET_POWER writes "2\n", SET_ATTRS "0x80\n" (bus-powered reporting, no remote wake). [Exact configfs.c](https://github.com/Drzet/linux/blob/781ee925acaecb234447a2cf9dbe676c7a460f1f/drivers/usb/gadget/configfs.c) blob51df6d1d1487afe018c46e4c62ee37c82602a9c3 MaxPower_store assigns c.MaxPower. [composite.c](https://github.com/Drzet/linux/blob/781ee925acaecb234447a2cf9dbe676c7a460f1f/drivers/usb/gadget/composite.c) blobdf39e3487c1f3b03c7105f8933a7faf201bd6069 encode_bMaxPower divides mA by2 for HS/FS; descriptor bMaxPower1. set_config chooses declared power and calls usb_gadget_vbus_draw; return is not checked. reset requests100mA, disconnect0, suspend2, resume config power. Not hardware enforcement. [UDC core](https://github.com/Drzet/linux/blob/781ee925acaecb234447a2cf9dbe676c7a460f1f/drivers/usb/gadget/udc/core.c) blobf6da12b553a0eee8faeaddb90aacd33e7a6f4ac0 calls driver callback. [DWC3 gadget.c](https://github.com/Drzet/linux/blob/781ee925acaecb234447a2cf9dbe676c7a460f1f/drivers/usb/dwc3/gadget.c) blobee837235630ad9caf17b978029ef4d63c3c206d1 dwc3_gadget_vbus_draw uses legacy usb2_phy set_power or async power_supply input-current limit; returns -EOPNOTSUPP if no supply/notifier. Selfpowered flag just software state. [core.c](https://github.com/Drzet/linux/blob/781ee925acaecb234447a2cf9dbe676c7a460f1f/drivers/usb/dwc3/core.c) blobfd5c2cd36c595c8b67a75e8791491fae0811b4c3 looks for legacy usb-phy or usb-psy-name, generic phy is distinct. Re-read oneli.dts766611a7b3a6e78fab2e14437d0a2c6b6bc694db, sm8475.dtsi5376f55537cd01fc286a071cfc0bad078cf7199d, sm8450.dtsib8793482b1815babe50a8cb8f9869d5d1a46938f: no usb-phy, usb-psy-name or charger link in controller; oneli uses generic phys/phy-names. [INFERRED] native current-limit request has no identified effective provider and may return unsupported. No proof of actual charger/PMIC state inherited from bootloader, VBUS consumption, current enforcement, or power source. No use of stock charging current as a proxy for native.

[USB-IF electrical compliance guidance](https://compliance.usb.org/index.asp?UpdateFile=Electrical), Peripherals may support both bus-power and self-power modes: actual average VBUS draw must not exceed bMaxPower of active config regardless of power source; accurate GetStatus; self-powered reporting alone doesn't authorize excess draw. Suspend limit 2.5mA per ECN. Thus 2mA unsupported; do NOT simply mark self-powered or set max500 arbitrarily.

**Exact missing electrical preflight/measurement:** separately authorized physical characterization (not this review; no current device reads). Use protected, isolated USB2 standard downstream data port, known 5V current budget, no PD/charging/CDP assumptions, data-transparent calibrated inline VBUS current/voltage instrument (accuracy including uncertainty sufficient to distinguish 2mA; proposed resolution0.1mA or better), current-limit/protection and safe cable/CC topology that preserve actual data path. Verify source voltage, protection and instrument calibration/zero independently before connection. Battery state and charger policy must be identified; stock/recovery baseline alone not proof. Need continuous VBUS current/voltage trace for exact native composition across departure/preconfiguration, configured interval, suspend/resume if applicable, teardown/reset/hang, correlated with USB configuration state; capture inrush/peaks and sustained worst-case average with uncertainty. Standard USB2 SDP preconfig <=100mA, configured <=declared mA and host budget (max500mA), suspend <=2.5mA; verify no backfeed, undervoltage/overcurrent or port resets. Keep 2mA only if credible upper bound including measurement uncertainty <=2mA during configured operation and other state limits met. Measurement on existing Android/bootloader or USB software descriptor fields cannot establish it. If no bound without live trial, power gate remains HOLD; coordinator must separately approve a protected characterization approach with source-backed conservative declaration within host budget and matching descriptor change before activation, not use unverified 2mA to bootstrap measurement. For a justified even-mA value P, exact transport SET_POWER literal and both config descriptors' bMaxPower=P/2 must be revised; if source mode differs bmAttributes/GetStatus also reviewed. No numeric P chosen or edits made here. Re-run matcher/fixtures/static and private image identity qualification for any change. Host must also prohibit cdc_acm/serial probing, shared ID collisions, and preserve physical recovery preflight. No live measurement, USB access or electrical change in this task.

**STOP. Packaging HOLD** until private exact enabled cross link passes all original checks and explicit symbol audit, and power requirement resolved. Shared kernel shutdown remains unbounded; supervised physical recovery and timing-inconclusive policy unchanged. Published fixture lock remains0. No changed production code, kernel, CI or enabled binaries.
