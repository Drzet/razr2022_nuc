# Round 23: timing-only kernel identification PID 1

This is a standalone diagnostic executable, not an Android boot image. It changes no storage, does not mount filesystems, starts no shell, and loads no modules or USB functions. It is not a general init system. The coordinator must approve the exact artifact and owner-local packaging before device use. Preserve the Test 5 mainline Image and stock v4 partners.

## Classification contract

The successful uname().release must match the **entire**, case-sensitive release string, not a prefix or the presence of a version substring. These values come from coordinator STATUS at 21cee93fcd009bc681191b55023ecc87c6317bd1.

| Result | Exact release or condition | PID 1 delay | Nominal host interval* | Provisional window* |
| --- | --- | ---: | ---: | ---: |
| Stock | 5.10.233-android12-9-00008-gf5ac1bdc50ed-ab13743812 | 10 s | 33 s | 28–38 s |
| Mainline | 7.3.0-rc6-oneli-usb2diag1-g8358090d0078 | 40 s | 63 s | 58–68 s |
| Other | any other successful release (including malformed nonterminated result) | 70 s | 93 s | 88–98 s |
| uname failure | nonzero syscall wrapper result, even if buffer looks correct | 100 s | 123 s | 118–128 s |

* [INFERRED] Only provisional host interpretation: stock control 30 s -> 53 s, stock control 10 s -> 33 s and Test 5 10 s -> 33 s imply 23 s aggregate overhead on those observations. Add 23 s to each programmed delay and use a deliberately conservative illustrative +/-5 s window; this is not a measured tolerance, confidence interval or proof that overhead remains constant. A new 40 s code is exclusive to exact mainline in this implementation. Do not compare a bare programmed delay with the host total.

Measure from confirmed disappearance of the fastboot USB device to the first reappearance of confirmed Android USB (same physical handset/port, Android identity, not merely a generic USB attach; verify Android via ADB when available). Record raw timestamped disconnect/attach events, host monotonic intervals, identity and any intermediate fastboot/other events. No new handset action in this assignment. Unexpected intermediate enumeration, missing endpoint, overlapping/unstable overhead, unexplained delay, or an interval outside these windows is indeterminate. A reboot loop or a USB/host timeout is not a release observation. Even an in-window interval is conditional evidence of a reported uname string, not cryptographic proof of kernel bytes. Do not repeat the unconditional 10 s trial.

PID 1 guard precedes uname and waits; ordinary execution returns 2. nanosleep resumes the remainder on EINTR; 128 consecutive interruptions or other sleep error lead to a resident pause, not an early reboot. Normal reboot uses RB_AUTOBOOT. If reboot returns (including 0), make at most one retry after 15 s, then stay alive in pause. The retry delays sit halfway between the regular codes under the same assumed overhead; if elapsed time is abnormal or retry possible, treat it as indeterminate. Neither this fallback nor any userspace mechanism guarantees a reboot when a kernel reboot call never returns. No forced reset or storage sync is added.

## Build and tests

From repository root on a Debian/Ubuntu host, install the standard cross compiler, ARM64 libc headers and binutils plus QEMU user mode (CI records the actual package versions):
```sh
sudo apt-get install gcc-aarch64-linux-gnu libc6-dev-arm64-cross binutils-aarch64-linux-gnu qemu-user make
make -C userspace/kernel-id host-test
make -C userspace/kernel-id all
make -C userspace/kernel-id arm-test
make -C userspace/kernel-id OUT=out-repeat all
cmp userspace/kernel-id/out/init userspace/kernel-id/out-repeat/init
sha256sum userspace/kernel-id/init.c userspace/kernel-id/out/init
```
The regular executable is userspace/kernel-id/out/init. The same compiler/inputs/flags are necessary for the recorded digest; reproducibility across different toolchains is not claimed. ELF64 AArch64, no INTERP, dynamic section or NEEDED dependency. Link-wrap tests compile the production translation unit with renamed main and wrap getpid, uname, nanosleep, reboot and pause; they inject exact strings, near misses, syscall failures, remainder, guard and retry behaviour. The ARM64 tests use the same cases with the mocked operations, not the real handset kernel. Neither test runs a real reboot; do not launch the production binary as PID 1 on a host. No boot image is produced.

## Separate serial follow-up proposal (not part of this executable)

After exact kernel identification and the USB owner's UDC review, reuse scripts/oneli-usb-acm.sh's one CDC ACM function, dynamic port_num, explicit authorized identity and EF/02/01 contract (Round 4). Do not assume that the firmware-supplied stock tree instantiates a UDC or that Android USB reconnect establishes an ACM gadget. Use the actual observed UDC and matching modules only after coordinator agreement.

Proposed protocol: host sends one ASCII line `RAZR_CHALLENGE_V1 <32 lowercase hex nonce>\n`, generated anew on each connection. Device accepts exactly that grammar, maximum 64 input bytes, and replies `RAZR_ID_V1 <same nonce> <decimal release-byte-length> <literal uname release>\n`. The response preserves the complete successful release (maximum 64 bytes; reject nonprintable bytes or missing terminator rather than silently truncating); on failure return a separate `RAZR_ID_ERROR_V1 <same nonce> UNAME_FAILED\n` or malformed-release status. Host compares exact nonce, declared length and entire release; a cached log or COM port alone does not pass. No shell, command execution, storage operations, secrets or generic request handler. A challenge is a liveness check, not authentication.

Proposed follow-up independent deadline: PID 1 starts a monotonic 60 s reboot timer before any USB setup; an isolated child handles bounded discovery (at most 15 s), tty open, read (at most 5 s per challenge), reply write (at most 5 s), at most 2 valid replies. Use nonblocking I/O and poll deadlines, cap buffers, discard partial/oversized/malformed input and do not extend the overall deadline on activity, connection failure or host absence. At deadline PID 1 requests normal reboot regardless of USB success, with the same bounded delayed retry and resident hold if reboot returns. These values are proposed, not implemented or hardware-validated. The child cannot own or extend the reboot timer. Preserve timing-only executable unchanged. USB transport, power, and reboot liveness depend on the running kernel; defer actual serial implementation/integration until the USB review and explicit coordinator selection.
