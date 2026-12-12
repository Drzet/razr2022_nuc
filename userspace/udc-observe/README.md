# Test 7: read-only UDC registration observation

Coordinator Round 27 at b4be3a21b623ff679c06f101eec9d95e123ae3a7, based on unchanged Test 6 release gate/reboot policy in userspace/kernel-id/init.c at 4dd5df246f6b2f0fe6e42a48ea41b663431f9572. USB observation contract: [USB 6f87f7c9](https://github.com/Drzet/razr2022_nuc/blob/6f87f7c98bac6012f7fd4421632585d80eb144b3/docs/handoffs/2026-10-13-usb-tenth-round.md), opening Round 23 section. This source builds only a standalone static AArch64 PID 1; never packages a phone image. No device action in Round 27.

## Contract

- Guard getpid() == 1, record monotonic start. Child does exact full uname release gate **7.3.0-rc6-oneli-usb2diag1-g8358090d0078**, mount check and observation. PID 1 retains absolute cutoff at start+10 s and reboot deadline independent of the child. One byte enum result through nonblocking anonymous pipe; reject late/invalid/failed result. At cutoff or after result, SIGKILL child and waitpid WNOHANG only. No unbounded join, no USB operation or device file open in the parent. A child in uninterruptible sleep need not exit immediately; no user-space guarantee against a stalled kernel or reboot syscall.
- Only a fresh read-only sysfs mount on an existing empty /sys directory on RAMFS/TMPFS root, same mount ID as root, opened without symlink following. Verify filesystem type and mount ID via fstatfs and statx STATX_MNT_ID, source/type sysfs, MS_RDONLY|MS_NODEV|MS_NOSUID|MS_NOEXEC. No remount or overmount of unexpected mount. Existing separate sysfs may be used only if read-only; existing writable sysfs rejected. Postmount verification mandatory. Open class/udc from verified directory descriptors without following directory symlinks, check sysfs magic, read-only flag and same mount ID. No /proc dependency in executable.
- Exactly six successful samples at elapsed 0–5 s relative to verified sysfs preparation, on absolute monotonic one-second grid. 500 ms maximum lateness/individual sample completion slack, whole observation cutoff 10 s from PID1 start. Reject failed/late sample, short/error enumeration, symlink without resolved sysfs directory on same mount, unexpected entry, multiple entries, changing names or resolved inode/device, disappearance after presence, or only one final observation. Failures may stop sampling early; cannot be classified positive. Enumerate at most 64 entries; skip only . and ..; never guess UDC name. Empty only if all six samples succeed and all empty. Stable single if same resolved name/identity throughout every nonempty sample and last two samples both single (earlier empty allowed).
- Failure reasons distinct internally: unsafe/missing sys mountpoint, mount failure, postmount verification failure, class absent, unsafe class, read failure, unresolved, multiple, unstable, clock failure, timeout, worker/IPC failure, other release, uname failure. No literal UDC name or error transmitted in timing channel. No writes to sysfs attributes, no state/speed/function reads, no gadget/configfs/module/shell/role changes, no storage mount or writes.

| Outcome | Total PID1 delay | Nominal host return* | Provisional window* |
| --- | ---: | ---: | ---: |
| Indeterminate (including unavailable sysfs or class) | 15 s | 38 s | 33–43 s |
| Verified always empty | 45 s | 68 s | 63–73 s |
| Stable resolved single | 75 s | 98 s | 93–103 s |
| Other release or uname failure | 105 s | 128 s | 123–133 s |

* [INFERRED] 23 s measured aggregate overhead in prior tests, assumed here with unmeasured +/-5 s tolerance; not a confidence interval. Owner's continuous host monitor must capture fastboot disconnect, intervening events and confirmed Android return (same handset/port/serial; stock Android identity, not generic USB attach). Any extra event, missed window, lost provenance, changed overhead, retry ambiguity or missing return is inconclusive. Positive timing only supports registration, not USB enumeration/ACM, cable attachment, working PHY, literal uname or kernel bytes. Empty only during this window, not exclusion of earlier/later registration.

Normal RB_AUTOBOOT. If reboot returns, one retry after 15 s (remaining nanosleep on EINTR); then resident pause. Absolute sleeps resume on EINTR with original deadline; cap 128 interruptions. Initial monotonic failure uses relative 15 s fallback without trustworthy timing; failed absolute sleep holds, never early positive reboot. Clock failure during observation maps indeterminate. Failure of kernel scheduling/reboot syscall is beyond userspace deadline guarantee. No external publication of boot images.

## Build and validate

Reuse Round 23 pinned CI structure and same static compilation/link flags. From repository root on Debian/Ubuntu:
```sh
make -C userspace/udc-observe host-test sanitizer-test
make -C userspace/udc-observe all arm-test
make -C userspace/udc-observe OUT=out-repeat all
cmp userspace/udc-observe/out/init userspace/udc-observe/out-repeat/init
sha256sum userspace/udc-observe/out/init
```
Host tests need compiler, make and sanitizer libraries; cross tests need gcc-aarch64-linux-gnu, libc6-dev-arm64-cross, binutils-aarch64-linux-gnu and qemu-user. The test TU includes actual production source and link-wraps destructive operations (mount/reboot) and injects release, filesystem metadata, times and IPC failures. Disposable real directory and symlink fixtures, mocked statfs/statx, real pipe/fork/poll cases with a deliberately stalled child bounded by short cutoff, no real reboot or mount. QEMU user tests do not establish device sysfs or kernel release. Exact compiler/package versions and artifact identity in successful CI evidence. Boot's packaging and any device action require separate coordinator selection. Stop here.
