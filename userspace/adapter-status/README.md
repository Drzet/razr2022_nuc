# Round 40 native FDT adapter status PID 1 (fixture release only)

Assignment 7c5c244c60b7577c3647a9852e636c062fb8ecbf; latest main b5d2377a8c7ff5c37f80798306cb226e1f2590d2 retains Userspace scope. Base cf91e230c99a3a6208091f1bfba73a0db1bc5f97. Reuse the Round 31 bounded read-only sysfs, worker, exact uname gate and monotonic reboot policy. No real handset, kernel/DT, vendor, USB, storage, gadget or boot packaging operations. Independent ABI at native kernel c9bccca263d203cc9679b87164b49748d2abd30a: arch/arm64/kernel/pi/oneli-fdt-status.h, oneli-fdt-test.c and oneli-fdt-test.h (adapt), arch/arm64/kernel/setup.c (sysfs_emit and late_initcall). Boot handoff 558d486ce791bd112000a6907dac8eb75e547adb. Fixture release is deliberately not the actual kernel release; **not a phone/packaging candidate**.

## Observation and ABI

PID1 guard, monotonic start, worker with 10 s absolute cutoff and one-byte result, nonblocking pipe, late results rejected, SIGKILL and WNOHANG only. Same verified read-only sysfs safety as Test 8: mount only a fresh read-only sysfs on existing empty same-mount-ID RAM initramfs directory; no remount, existing writable/unexpected mount or symlink refused. Child first compares full uname release against explicit compile-time EXPECTED_RELEASE. No observation on mismatch/failure. Verify /sys/firmware and oneli_fdt_status on the same read-only sysfs mount; open without symlink following, file must be regular. Read through EOF (maximum 8 bytes plus one overflow-detection byte), never accept merely a prefix, partial line or trailing data. The producer emits canonical ASCII unsigned decimal: v1 <status> <valid> followed by exactly one newline, single spaces, no leading zeros, no signs. Reject unknown version/code, malformed/oversize records and invalid combinations internally, all mapped to unavailable. No status writes or follow-up USB check.

Producer initializes BOUNDS/valid=0, sets MALFORMED/valid=0 before valid_tree, then valid=1 after bounded structural validation and preserves that bit when adapt returns its code. Thus 2/0 and 3/0 are real producer rejections (not malformed status records); 2/1 and 3/1 can be returned from later adapter checks while the outer validity bit remains 1. Retain all exact 2..12/1 rejection outcomes. 0/0 unrun maps unavailable, 0/1 and 1/0 inconsistent; 4..12/0 inconsistent with the pinned producer. 1/1 alone selected; valid=1 does not prove physical backing, successful topology, UDC or USB. Absence, unreadable, unrun, bad record, version/code/combination, timeout etc remain distinct enums internally but share unknown timing. Kernel release mismatch/uname failure has its own timing. If PID1 cannot run/reboot or status sysfs cannot be exported, this diagnostic cannot provide a reliable physical result.

## Timing protocol

Total delay from PID1 start, no added probe time. 15 s first deadline, 26 s slot spacing, existing 15 s retry on any reboot return then resident hold. 26 is the smallest integer uniform spacing above 25 s that keeps a normal ±5 s window disjoint from all 15 s shifted retry ±5 s windows (under the same overhead assumption). All sixteen outcomes have distinct windows. Absolute sleep resumes on EINTR; bounded 128 interruptions; failed sleep holds. Initial clock failure uses 15 s relative fallback (not reliable timing). No guarantee against kernel scheduling or reboot syscall stalling.

| Outcome | PID1 delay | Nominal Android return* | Provisional window* |
| --- | ---: | ---: | ---: |
| Unavailable / unknown (includes unrun 0/0) | 15 s | 38 s | 33–43 s |
| Selected, valid 1 (`1/1`) | 41 s | 64 s | 59–69 s |
| Bounds, valid 0 (`2/0`) | 67 s | 90 s | 85–95 s |
| Malformed FDT, valid 0 (`3/0`) | 93 s | 116 s | 111–121 s |
| Bounds, valid 1 (`2/1`) | 119 s | 142 s | 137–147 s |
| Malformed FDT, valid 1 (`3/1`) | 145 s | 168 s | 163–173 s |
| Identity, valid 1 (`4/1`) | 171 s | 194 s | 189–199 s |
| Memory, valid 1 (`5/1`) | 197 s | 220 s | 215–225 s |
| Chosen, valid 1 (`6/1`) | 223 s | 246 s | 241–251 s |
| Placement, valid 1 (`7/1`) | 249 s | 272 s | 267–277 s |
| Reservation, valid 1 (`8/1`) | 275 s | 298 s | 293–303 s |
| Unsupported runtime data, valid 1 (`9/1`) | 301 s | 324 s | 319–329 s |
| Dynamic, valid 1 (`10/1`) | 327 s | 350 s | 345–355 s |
| Capacity, valid 1 (`11/1`) | 353 s | 376 s | 371–381 s |
| Template, valid 1 (`12/1`) | 379 s | 402 s | 397–407 s |
| Release mismatch / uname failure | 405 s | 428 s | 423–433 s |

* [INFERRED] Add the prior measured aggregate overhead 23 s (Test 4/5/6/7/8 evidence), not established for a changed kernel/tree. ±5 s is the previously used provisional tolerance, not a measured distribution or confidence bound. New kernel boot/reboot overhead may differ, particularly after adapter selection. Retry windows (normal center +15 s ±5) are all inconclusive; missing return, extra USB events, changed overhead, lost input identity, missed windows or retry ambiguity inconclusive. Never select nearest code. Any actual trial requires coordinator acceptance of this longer 405 s maximum and actual release/build record plus updated timing calibration/interpretation. No device trial authorized.

## Build and verification

Explicit release input is mandatory. The build fixture is `fixture-release.txt` (oneli-round40-fixture-not-a-kernel). The generator requires exactly one safe ASCII token 1..64 bytes followed by a newline, refuses absent/invalid/oversized input, regenerates changed header even in existing OUT. No guessed release or run-time override. CI is automatic only on owned paths, host tests/sanitizer and release-input gate before cross tools. From repo root:
```sh
make -C userspace/adapter-status release-test
make -C userspace/adapter-status RELEASE_FILE=fixture-release.txt host-test sanitizer-test
make -C userspace/adapter-status RELEASE_FILE=fixture-release.txt all arm-test
make -C userspace/adapter-status RELEASE_FILE=fixture-release.txt OUT=out-repeat all
cmp userspace/adapter-status/out/init userspace/adapter-status/out-repeat/init
```
For a later separately assigned final build, use the actual pinned native build record's exact kernelrelease file, one canonical newline-terminated token, verify its provenance/hash first, pass absolute RELEASE_FILE path and new OUT to the same host/sanitizer/all/arm-test gates and repeat build. Record the release text and generated header with the tested source, toolchain, artifact, ELF and hashes. Do not infer a release from SHA or use fixture artifact in phone packaging. No final release selected here.

All 118 C cases run against production source with mocked mount, metadata, clock, uname and reboot; real disposable file fixtures cover each code/valid pair, malformed, missing, unsafe, oversized, short reads, post-line errors and release guard. A real anonymous pipe/fork/poll blocked-worker test and a separate blocked status-read witness (child writes marker before stalling) establish bounded parent return. No real mount, reboot, kernel status export or handset test. Reuse Round 31 fortify wrappers and static compile flags. QEMU user tests mock syscalls, not a guest kernel.
