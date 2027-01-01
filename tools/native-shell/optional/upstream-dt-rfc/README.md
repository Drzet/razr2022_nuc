# Oneli upstream device-tree RFC (not selected)

Three research patches against Linus's tree at `4282ca8931bb8199f569bb2bb46752b22b6b31f4`. This is **not** a normal optional recipe against 6ae44419, is not in any release, and does not make a bootable Oneli. It is an upstream preparation series under issue #177. No storage follow-up, loader or pinctrl driver/binding change is included; those must remain separate. Patches are RFCs without a human DCO sign-off, not ready to mail to the kernel lists.

## Sources and licences

- `0001-bindings.patch`: existing Linux binding file, GPL-2.0 (as specified in its SPDX header).
- `0002-sm8475-base.patch`: reduced from [Danila Tikhonov's BSD-3-Clause SM8475 source](https://github.com/sm8450-mainline/linux/blob/bf1d29fced6e156dd6090a9b6600a8c44259c114/arch/arm64/boot/dts/qcom/sm8475.dtsi); his copyright is retained. [Esteban Urrutia's pending SM8475 TLMM v2](https://lore.kernel.org/r/20260802-sm8475-tlmm-v2-0-a93e1d1cb53b@proton.me) is separate and not copied. Do not claim its work or use a false SM8450-compatible fallback.
- `0003-oneli-board.patch`: reduced from the [BSD-3-Clause Margay3 board tree](https://github.com/Drzet/linux/blob/252b9e4b512f/arch/arm64/boot/dts/qcom/sm8475-motorola-oneli.dts); Makefile hunk follows Linux's licence. Board facts cross-checked against [Motorola's published board base](https://github.com/MotorolaMobilityLLC/kernel-devicetree/blob/90fa7be1db5bd47202673d4431408659149a7359/qcom/cape-moto-oneli-base.dts), [PVT overlay](https://github.com/MotorolaMobilityLLC/kernel-devicetree/blob/90fa7be1db5bd47202673d4431408659149a7359/qcom/cape-oneli-pvt-overlay.dts), HARDWARE and LESSONS. No Motorola firmware, vendor code, DTB or dump included.
- Existing upstream [GCC](https://github.com/torvalds/linux/commit/20e06dc8c97010c36dd608fbfbed07272f621e1a), [UFS PHY](https://github.com/torvalds/linux/commit/ef2bd6c969830c7e42c23bcaf9d533db77420512), [PCIe0 PHY](https://github.com/torvalds/linux/commit/9e953732c3ed02b19698bf4af05396a3573681e1), [USB3/DP PHY](https://github.com/torvalds/linux/commit/9583243a524c0ea4dd08541900ab2c7da95ce13f) remain upstream code. No duplicate driver series.

## Validation (1 January 2027)

In an isolated cloud checkout of the pinned public Linux source, dtschema 2026.12, cross GCC 14.2, YAMLlint 1.38. Apply in order with `git apply "$PATCHDIR"/0001-bindings.patch "$PATCHDIR"/0002-sm8475-base.patch "$PATCHDIR"/0003-oneli-board.patch`, where PATCHDIR is this folder's absolute path. Run:
```sh
make ARCH=arm64 DT_SCHEMA_FILES=arm/qcom.yaml dt_binding_check
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- defconfig
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- CHECK_DTBS=y qcom/sm8475-motorola-oneli.dtb qcom/sm8450-qrd.dtb
```
For literal `dtbs_check`, narrowed the qcom Makefile's build list locally to those two DTBs with `dtb-y := $(filter sm8475-motorola-oneli.dtb sm8450-qrd.dtb,$(dtb-y))` and equivalent `dtb-` filter; ran `make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- dtbs_check dtstree=arch/arm64/boot/dts/qcom` and restored the temporary Makefile change. Both compiled and were validated: **exit 0**, no diagnostic for QRD, one known unmatched `qcom,sm8475-tlmm` schema for Oneli. Kbuild does not treat schema diagnostic warnings as failure; this is not a clean schema pass until Esteban's binding is settled. `dt_binding_check` regenerated the schema, ran document/lint/style checks for arm/qcom.yaml: **exit 0, no diagnostics**. Direct `dt-doc-validate` likewise returned 0. Reverse apply checks passed for all three. Checkpatch found no errors and generic new-file MAINTAINERS notices; patch-2 prose wrapped. No phone, kernel build or CI.

## Limits and way back

Storage, display, Wi-Fi, radio, extra drivers and real loader memory/entropy/initrd backing are outside this series. Secure GPIO exclusions retained. Inherited firmware reservations still need full physical-device evidence. Never flash these as-is; remove the three patch files from the isolated test checkout to return to the upstream baseline. No upstream posting without the owner's separate approval; human authorship and AI-assisted disclosure to be reviewed.
