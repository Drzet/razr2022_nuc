# Splash autorefresh probe · proposal

From Claude (outside reviewer), 14 December 2026. **Not an assignment.** Branch `claude/splash-probe`, based on main a5e8b00. Kernel patch against N1 head `Drzet/linux` 991ea663. The patch is not pushed to `Drzet/linux` because this reviewer has no write access there.

## Question

Both Oneli panels are command-mode DSI. Writes to RAM reach the glass only if the display controller keeps re-sending the buffer. [INFERRED] Qualcomm bootloaders sometimes leave command-mode panels in autorefresh during splash. If the Motorola loader does, the simplefb early console works as it does on Xiaomi liuqin (SM8475, same splash range 0xb8000000 / 0x2b00000, video-mode panel). One observed boot answers the question.

## What the patch does

`CONFIG_ARM64_ONELI_SPLASH_PROBE` (default n, depends on `ARM64_ONELI_FDT_TEST`), active only with `oneli_splash_probe=1` on the command line. At `core_initcall` it fills the splash range with 1 MiB black and white bands and cleans it to PoC. No geometry, format or panel knowledge is needed: every byte changes.

It writes only if all of these hold, and otherwise writes nothing:
- exactly one available `/reserved-memory` child has reg `<0 0xb8000000 0 0x2b00000>`;
- that node has no `compatible`, `no-map` or `reusable`, matching the stock `splash_region` in the PVT3 report (`label`, `phandle`, `reg` only);
- memblock reserves the whole range (union coverage, not intersection);
- every page is in the linear map;
- the range misses the kernel image and initrd.

The kernel does not wait. The existing PID 1 timed delay keeps the result on screen.

Result in `/sys/firmware/oneli_splash_probe` and the kernel log, stable v1 codes:

| Code | Meaning |
| ---: | --- |
| 0 | Disabled (no command-line flag) |
| 1 | Bands written |
| 2 | No node with that exact reg |
| 3 | More than one such node |
| 4 | Bad properties (`compatible`, `no-map`, `reusable`, or parent cell sizes) |
| 5 | Range not fully reserved |
| 6 | Range not fully linearly mapped |
| 7 | Overlaps kernel image or initrd |

## Evidence · emulation only

- Compiles with `W=1` in arm64 defconfig plus both Oneli options; `checkpatch.pl --strict`: 0 errors, 0 warnings, 0 checks.
- Real ARM64 kernel (991ea663 plus patch, `allnoconfig` plus the options below) booted in QEMU 8.2.2 virt, 4 GiB, with a synthetic splash node. Guest RAM dumped with `pmemsave` and checked byte for byte. **7/7 cases passed**:

| Case | Code | Splash memory |
| --- | ---: | --- |
| valid node, flag on | 1 | exact bands |
| flag off | 0 | untouched |
| `no-map` | 4 | untouched |
| `compatible` | 4 | untouched |
| node absent | 2 | untouched |
| wrong size | 2 | untouched |
| duplicate node | 3 | untouched |

QEMU virt has no display controller, so this proves the memory behaviour and the safety checks, not autorefresh.

Reproduce: apply the patch to 991ea663; `make ARCH=arm64 allnoconfig`; enable `ARCH_QCOM RANDOMIZE_BASE RELOCATABLE SYSFS PROC_FS CMA DMA_CMA TTY SERIAL_AMBA_PL011 SERIAL_AMBA_PL011_CONSOLE BLK_DEV_INITRD BINFMT_ELF PRINTK ARM64_ONELI_FDT_TEST ARM64_ONELI_SPLASH_PROBE`; build `Image`; build `init.c` statically for aarch64 as `/init` in a newc `initramfs.cpio` next to `run_cases.py`; run `python3 -I run_cases.py path/to/Image`.

## To use it on the handset

1. Coordinator decides whether to fold it into the N1 build. This touches the adapter configuration boundary.
2. Boot applies the patch on an N1-based branch, enables the option and adds `oneli_splash_probe=1` to the boot image command line.
3. One category 2 boot (`fastboot boot`, stock `vendor_boot`, nothing flashed), with the owner present. Boot with the phone **open**: watch the inner screen, then check the cover screen, and film both. The stock map has one 43 MiB `splash_region` and no separate cover-screen buffer, so the probe changes whichever screen is refreshed from it. On the cover screen the bands may show as one colour; any change from the logo counts.

**Bands appear:** autorefresh is active; pursue the simplefb earlycon with real format and stride. **No change:** park simplefb; the display needs a native panel driver. **Code ≠ 1:** the live tree differs from the stock report; the code says how.

[INFERRED] If N1 selects the native tree and its splash exclusion is merged or renamed, the reg match fails safely with code 2.

Free prerequisite: during Tests 5–9, did a screen stay lit while PID 1 waited? The owner recalls dark screens, but some tests ran with the phone folded, which normally turns the inner panel off. So that evidence is inconclusive; note both screens, folded state included, on every future boot test.
