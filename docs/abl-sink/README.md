# Own device tree through the loader · ABL sink proposal

From Claude (outside reviewer), 14 December 2026. **Not an assignment.** Built at the owner's request on branch `claude/abl-sink`, based on main 5360b1a. Host-only tooling: nothing here has run on the handset.

## The question

Can the Motorola loader boot Linux with **our** device tree, applying its own memory fixups to it, instead of the stock tree that N1's adapter reconciles in-kernel?

## Why this is worth one trial

| Evidence | Source |
| --- | --- |
| Native DTB with the stock PVT overlay fails: `FDT_ERR_BADOFFSET, no /__symbols__` | `RECOVERY.md`, Round 47 |
| The only own-tree attempt (v2, 12 Dec) returned to fastboot with no explanation | `STATUS-through-round50`, first RAM trial |
| Rounds 12–13 tried to *skip* the stock overlay (16 exact PMIC matches) and stopped there | `STATUS-through-round50` |
| 16 Oct review set aside the Xiaomi overlay sink and v2 format | `COORDINATOR_REVIEW_2026-10-16.md` L127 |
| Xiaomi liuqin (SM8475) hit the same bounce: mainline DTB "thrown back to fastboot in 4.3s", stock DTB accepted in the same image | [`abl-dtb-ids.py`](https://github.com/yzddmr6/xiaomipad-6pro-mainline/blob/main/tools/lib/abl-dtb-ids.py) |
| Xiaomi fixed it by mirroring root identity from the accepted stock DTB, and by exporting every label stock overlays reference in `__symbols__`, pointing at an inert sink. Their loader's mandatory overlay apply then succeeds and writes only into the sink. They ship header v2 with the DTB in the boot image. | [`build-bootimg.sh`](https://github.com/yzddmr6/xiaomipad-6pro-mainline/blob/main/tools/lib/build-bootimg.sh), [`abl-symbols.py`](https://github.com/yzddmr6/xiaomipad-6pro-mainline/blob/main/tools/lib/abl-symbols.py) (MIT) |

[INFERRED] Our two failures match the two Xiaomi failure modes. Motorola's loader is a different binary, so only a trial can confirm it.

## What the tool does

`tools/abl-sink/oneli_abl_sink.py` is an independent MIT implementation of Xiaomi's approach, with no code copied.

- **`prepare`:** takes the native DTB, stock `vendor_boot.img` and stock `dtbo.img`, and produces the boot DTB.
  - Copies the root identity properties of stock base DTB 0 (the index Round 11 observed on the handset). The root `compatible` is copied by default, as Xiaomi's proven mode does; `--keep-native-compatible` turns that off.
  - Adds a sink node with its own phandle, and `/__symbols__` mapping the union of every stock overlay `__fixups__` label and every stock base label to it.
  - Adds the marker `oneli,abl-sink-marker = "v1"` and `/chosen/bootargs`.
  - Verifies with libfdt `fdtoverlay` that every DTBO entry applies alone and all apply together. Nothing outside the sink and `/__symbols__` may change, apart from reported target-path fragments.
  - **Stops** on any of these: a target-path to a node we lack, a raw-phandle target, a root fragment overwriting the marker or selection identity, a native DTB that already has `__symbols__`, a missing `/memory`, or a missing stock `msm-id`/`board-id`.
- **`ramdisk`:** deterministic newc initramfs holding the static PID 1 probe. Dynamic executables are rejected.
- **`pack`:** header v2 using the project's pinned AOSP mkbootimg (`ntherning/mkbootimg` 7209a716) with Xiaomi's Qualcomm layout (kernel 0x8000, ramdisk 0x1000000, tags 0x100, DTB 0x1f00000, 4 KiB pages). The output is then independently unpacked and compared byte for byte.
- **`init/abl_probe_init.c`:** the PID 1. It reports through the reboot delay, the channel Tests 5–9 used.

## Evidence · offline and emulation only

`python3 -I tests/abl-sink/test_abl_sink.py`: **18/18 passed**, with the optional cases enabled.

- Synthetic stock bases and overlays, including a gzip DTBO entry, a root fragment adding `/hypervisor`, local fixups, and labels shared with native nodes. All apply only into the sink; real nodes are byte-identical afterwards.
- **Control:** the same overlay applied to the native DTB without the sink fails, reproducing Round 47.
- Every fail-closed case above stops with the reason named.
- Stock input as a real vendor_boot v4 built by the pinned mkbootimg.
- **The real native DTB** (approved `4e155122…`, 108559 bytes, from `Drzet/linux` 991ea663) passes `prepare`.
- PID 1 booted in QEMU virt with a real ARM64 kernel reports class A, B and C correctly.
- **End to end:** real native DTB, kernel Image and probe ramdisk, packed as header v2, then unpacked with matching fields.

**Real stock files (14 Dec, owner-supplied, deleted after the run):** `vendor_boot.img` and `dtbo.img` matched their pinned SHA-256. `prepare` passed on the approved native DTB ([report](evidence/real-stock-prepare-2026-12-14.json)):
- all **4** DTBO entries apply alone and together, writing only into the sink;
- **0** target-path fragments, **0** new root nodes, **0** root properties set by overlays;
- **124** overlay labels, all within the **1445** labels exported from the 2 stock bases;
- root identity copied from base 0: `compatible`, `model`, `qcom,msm-id` (0x212), `qcom,board-id` (0 0) and Motorola's `channel-id-map`; `chassis-type` removed. Base 1 differs only in `qcom,msm-id` (0x21c). Neither base carries `qcom,pmic-id`.

**Confirmed:** the owner read `/sys/devices/soc0/soc_id` = **530 (0x212)** on stock Android on 14 Dec, matching base 0. Index 0 is the right identity source.

Not established: whether Motorola's loader accepts a header-v2 image with its DTB, which stock overlays it applies (including runtime ones), and whether the real stock DTBO contains target-paths to Motorola-only nodes. `prepare` answers the last point offline with the real files.

## Owner procedure on cat5 · local files only, nothing committed

Inputs, checked by SHA-256:
- `vendor_boot.img` `1c27e22565f6f50919812bfcb5254cea2f3b629d98f5c26a7b54f5ece452036e`
- `dtbo.img` `daf02eb24af55cf4c20569db51b5bca70f0550d035846672ef3054f0c0484bd0`
- the N1 release (`7.3.0-rc6-g991ea663ec98`, artifact 16752336016): its `Image` and its DTB `4e1551224f0b04f6110f5f911484776326bd98b0b7dd8129af3635d29f94c065`
- AOSP mkbootimg: `git clone https://github.com/ntherning/mkbootimg && git -C mkbootimg checkout 7209a7164f1772db43f92928012c86a00f6202ff`

Needs `device-tree-compiler`; a static ARM64 `gcc` is native on the Pi.

```
S="python3 -I razr2022_nuc/tools/abl-sink/oneli_abl_sink.py"
gcc -static -O2 -o init razr2022_nuc/tools/abl-sink/init/abl_probe_init.c
$S prepare --native-dtb sm8475-motorola-oneli.dtb --vendor-boot vendor_boot.img --aosp mkbootimg \
   --dtbo dtbo.img --cmdline "panic=10 clk_ignore_unused pd_ignore_unused" \
   --out-dtb abl-boot.dtb --report abl-report.json
$S ramdisk --init init --out abl-ramdisk.cpio
$S pack --kernel Image --ramdisk abl-ramdisk.cpio --dtb abl-boot.dtb --aosp mkbootimg --out abl-sink-v2.img
```

If `prepare` stops, that is the result: the report names the stock fragment or label that blocks it. Share `abl-report.json` (names, counts and hashes only).

## The trial · category 2, after the coordinator's recovery check

`fastboot boot abl-sink-v2.img`, phone open, owner present. Nothing is flashed and the slot doesn't change. Time from fastboot disconnect to Android USB enumeration, as in Test 9 (provisional overhead about 23 s).

| Observed | Meaning |
| --- | --- |
| Back in fastboot within seconds, no Android | Loader rejected the image or DTB (Xiaomi's 4.3 s signature) |
| Android after about 35–50 s | Kernel ran on our tree and panicked early (`panic=10`) |
| about 113 s (class A) | **Our tree arrived and stock overlays wrote into the sink** |
| about 173 s (class B) | Our tree arrived; sink untouched |
| about 233 s (class C) | Kernel ran on some other tree |
| about 293 s (class D) | Device tree unreadable |
| No return after 6 min | Hang; forced restart with the keys |

Classes are 60 s apart, well beyond the ±5 s tolerance.

**If class A or B:** the loader hands Linux our own tree with its real memory fixups. For booting on A, that removes the need for the adapter, the status-9 hunt and stock-tree reconciliation, with no `vendor_boot` write. It doesn't replace N1 as evidence, and the coordinator decides what follows.

## Trial results · 14 December 2026, owner-run, category 2

All via `fastboot boot` from cat5, slot A, stock `vendor_boot`, nothing flashed. Elapsed time runs from fastboot disconnect to `adb` seeing Android. N1 kernel `7.3.0-rc6-g991ea663ec98`; images built with this branch.

| Image | Fastboot | Result |
| --- | --- | --- |
| prepared tree (sink, stock identity), gzip kernel | Booting OKAY 10.4 s | Android after 24 s |
| stock vendor_boot trees (control), gzip kernel | Booting OKAY 10.4 s | Android after 22 s |
| prepared tree, raw kernel (as in Tests 5–9) | Booting OKAY 10.4 s | Android after 22 s |
| plain `fastboot reboot` (reference) | — | Android after 22 s |

`ro.boot.bootreason=reboot`. PID 1 never ran, and no image differed from a plain reset. [INFERRED] The Motorola loader rejects header-v2 images on `fastboot boot` and reboots, whatever the tree or kernel encoding. The tree and the sink were not exercised. The 12 December v2 trial landed in fastboot instead; the cause of that difference is unknown.

**Conclusion.** Own-tree delivery through a v2 RAM image is closed on this handset. For temporary boots the tree comes from stock `vendor_boot`, which is the case the N1 adapter handles. The sink remains relevant if our tree is ever placed in a v4 `vendor_boot` (a partition write, category 3): the real stock DTBO already applies only into the sink. Not pursued further without recovery qualification and a coordinator decision.

## Static look at the Motorola loader · 14 December 2026

Owner-supplied `bootloader.img` (SHA-256 `bcb59605…`, matching the October research record). Its `abl.elf` (`904890ff…`) and LinuxLoader PE (`5e6db957…`, module name `MotoBootModule`) both matched that record. Analysed with uefi-firmware-parser and capstone; the files were deleted afterwards. Only addresses and strings are recorded. Addresses are PE RVAs.

- The boot header version is field `+0x3c8` of the boot info structure; the code compares it with 2, 3 and 4.
- `UpdateBootParamsSizeAndCmdLine` (around `0x65708`) has a version ≤ 2 branch at `0x66ba4`. The `vendor_boot` lookups are only for version 3 (`0x66c84`) and version 4 (`0x66f14`).
- DTB acquisition (`0x67ef0`): version < 2 uses the appended-DTB route (`0x68028`); version ≥ 2 locates the DTB in the boot image, with a separate version-2 branch at `0x680a8`. It then runs DTBO load (`0x87690`), best-match selection (`0x6c160`), board DTBO, hypervisor overlays and the `user_dtbo` override. Errors include `Error: Device Tree blob not found` and `Error: Dtb overlay failed`.
- Motorola additions: `get_mbm_fdt` / `Reusing pre-selected fdt @ 0x%x` (`0x20034`, an earlier-stage pre-selected tree), and `MBM FDT doesn't support v3 format!`.
- **Header v2 support is present in code.** The 14 December rejections therefore come from a later step on that path, which static reading has not identified.
- Logs: `fastboot oem logdump` exists but returns `command restricted` on this retail unit (owner test). The bootloader's on-screen menu has a **Bootloader logs** item (string table at `0xe93be`); whether it keeps the previous session's log is untested.

Not pursued further: the adapter route covers RAM boots, so finding the exact v2 failure has low value now.

Credit: approach from yzddmr6/xiaomipad-6pro-mainline (MIT License, © 2026 yzddmr6).
