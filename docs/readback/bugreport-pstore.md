# Bugreport pstore readback · proposal and tool

From Claude (outside reviewer), 14 December 2026. **Not an assignment.** Branch `claude/readback`, based on main 11afa63. Host-only tool; nothing run on a device.

## Why

N1 keeps ramoops writes disabled until retention is shown. The stock comparison (STATUS, "Inconclusive") read only DropBox `SYSTEM_LAST_KMSG`. DropBox depends on BootReceiver importing the record, so an empty result cannot separate "DRAM wiped" from "not imported". Readback is currently unowned.

`adb bugreport` reads pstore directly. dumpstate's `DoKmsg()` dumps `/sys/fs/pstore/console-ramoops`, then `console-ramoops-0`, then falls back to `/proc/last_kmsg`, with no build-type check in the main path ([dumpstate.cpp](https://android.googlesource.com/platform/frameworks/native/+/master/cmds/dumpstate/dumpstate.cpp); fallback added in [this commit](https://gitlab.e.foundation/e/os/android_frameworks_native/-/commit/7d0a762ecaf9f4d005f0f6db913034c2e084d362)). No root needed. Output formats: [DumpstateUtil.cpp](https://android.googlesource.com/platform/frameworks/native/+/main/cmds/dumpstate/DumpstateUtil.cpp), [utils.cpp](https://android.googlesource.com/platform/frameworks/native/+/pie-release/cmds/dumpstate/utils.cpp).

## Owner procedure · category 1, stock Android on A, no root

1. Save work. `adb reboot`. Wait for full boot and unlock.
2. `adb bugreport after.zip` (takes a few minutes).
3. `python3 -I scripts/oneli-bugreport-pstore.py after.zip`. Share only the printed summary.

Bugreports contain personal data. Never commit or upload them.

## Outcomes

| Outcome | Meaning | Next |
| --- | --- | --- |
| `RETAINED` | Previous boot's console tail with a shutdown marker | Warm-reset retention and no-root readback both work on the stock path |
| `PRESENT_NO_SHUTDOWN` | Record present, no clean shutdown line | Retention likely; check `last_timestamp_s` against prior uptime |
| `EMPTY` | File visible, no content | Region kept but not written, or cleared |
| `DENIED` | File exists, unreadable by dumpstate | Pstore present; readback needs another route |
| `NOT_VISIBLE` | Fallback error | **Inconclusive**: wiped, console zone disabled, or directory not searchable |
| `UNRECOGNISED` | Section format not matched | Inspect the local report by hand; do not guess |

## Later, if persistence is enabled

`--marker REGEX` counts matching lines inside LAST KMSG only. `--show-marker-lines` prints them; use it only for lines designed to be sanitized, such as N1 reason codes.

[INFERRED] For stock Android to accept a buffer written by the native kernel, the writer must match the stock layout exactly. The sanitized PVT3 report shows the stock node carries only `reg`, `compatible`, `no-map`, `console-size` and `record-size`. So ECC, ftrace and pmsg sizes and `mem-type` are kernel defaults. A mismatch makes the stock ramoops driver discard the buffer.

## Limits

Stock-to-stock only. It does not show retention across the custom kernel's panic, watchdog or reboot path. Formats were verified from AOSP source, not from a Motorola bugreport. Tested on 11 synthetic cases: `python3 -I tests/readback/test_bugreport_pstore.py`.
