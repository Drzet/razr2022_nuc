# Oneli round 3 · USB2 integration · 12 December 2026

**Boot implements the kernel candidate. Userspace independently resolves USB identity and host compatibility.** USB and Power reviews are closed. No phone commands, flashing, boot image assembly or release in this round.

Read [rules](../AGENTS.md), [review and status](STATUS.md) and [workflow](WORKFLOW.md) on the same coordinator main revision. Verify the exact project inputs below and update only your own canonical handoff in place. Preserve previous results and check for intervening changes before pushing.

| Owner | Project branch | Input and handoff |
| --- | --- | --- |
| USB | `razr/usb` | [196f368f](https://github.com/Drzet/razr2022_nuc/blob/196f368fc0b1d261a0a964ef7dfb4d382275ee21/docs/handoffs/2026-10-13-usb-tenth-round.md) |
| Display | `razr/display-earlycon` | [4909839c](https://github.com/Drzet/razr2022_nuc/blob/4909839c7d2069d0a5c0844c610de6e84174f98a/docs/handoffs/2026-10-17-display-earlycon.md) |
| Userspace | `razr/userspace` | [30ca68eb](https://github.com/Drzet/razr2022_nuc/blob/30ca68eb49d4347395672aaca555d87c1a713af4/docs/handoffs/2026-10-11-userspace-debian.md) |
| Boot | `razr/boot` | [b9166dab](https://github.com/Drzet/razr2022_nuc/blob/b9166dab80d85261f6045538e72985991cf728d1/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md) |
| Power | `razr/power` | [a963ed40](https://github.com/Drzet/razr2022_nuc/blob/a963ed4077cac414651e417e76a4a578f2850a02/docs/handoffs/2026-10-12-power-fifth-review.md) |

## Boot — active · implement and validate

Project branch `razr/boot` at b9166dab for tooling and handoff. Kernel branch [razr/oneli-usb2-diag](https://github.com/Drzet/linux/tree/razr/oneli-usb2-diag) created at [7f3865ee17c37146e183a45cd8ff2b6c59d0e9ce](https://github.com/Drzet/linux/commit/7f3865ee17c37146e183a45cd8ff2b6c59d0e9ce). Use only this new kernel branch. No edits to legacy integration, radio, PTN or recovery branches/workflows. Preserve authorship, sign-offs and exact source references. Use the linked USB handoff for both rounds and the linked Power decisions.

1. Backport only [0645645582ee82e834e4039cf069671c8eb411af](https://github.com/torvalds/linux/commit/0645645582ee82e834e4039cf069671c8eb411af) for the bi_tcxo parent. Pair with the sm8475.dtsi usb_1_hsphy single ref clock change to GCC_EUSB3_0_CLKREF_EN. Retain the distinct DWC3 clock. Reconcile PTN/SNPS deltas in order from d513929e, 61202a82, d87632e8 and 1e526827 as pinned in USB round 1. No wholesale branch merge.
2. Implement the reviewed oneli fixed peripheral, high-speed-only path. Include the QUP/GENI, pinctrl, I2C5, GPI transport, PTN child, supplies/reset, PHY link and UTMI selection. Remove role switching for this path. Preserve the radio, GPIO91 ownership and disabled UFS, DP, USB3 PHY and display. No EUD writes or custom clock/regulator code.
3. Apply the Power table in a distinct reviewable board change. L5B 880000 and L10C 1200000 µV fixed, L2B 2700000–3300000 µV with existing PTN vote, HPM initialization per Power. BOB AUTO 3320000–3960000 µV is [INFERRED] for a development candidate only. Keep real parents and other consumers intact. No hardware authorization follows.
4. Derive a separate reduced config with built-in USB transport and providers including I2C_QCOM_GENI, QCOM_GPI_DMA, PHY_NXP_PTN3222 and PHY_SNPS_EUSB2. Preserve dual-role kernel support with DT fixed peripheral, modular ACM stack and modular PCI pre-power. Use LOCALVERSION=-oneli-usb2diag1. Do not mix December binaries or hard-code the old module count.
5. Reuse Boot preflight helper in diagnostic mode directly with the verified December snapshot, Rust and BusyBox. Adapt tooling for the new pinned kernel SHA, new release and reviewed config differences. Leave the historical workflow, checker and hashes intact. Reuse focused checks, including the radio and QEMU requirements. Compare against the verified December-toolchain reduced baseline in STATUS. Record every intentional or dependency-driven change. A distinct kernel commit changes the release suffix.
6. Run syntax and focused fixtures before pushing. Use automatic, path-filtered, read-only CI on the project branch pinned to the delivered kernel commit. Reuse existing validation code. Gate compilation on resolved Kconfig, supply and clock graph checks, schema and actual DTB inspection, including enabled suppliers, correct clock parent and single ref, preserved radio constraints and absence of new unresolved dependencies. Do not claim a hardware clock measurement. Preserve exact logs/configs on failure.
7. Once those checks pass, run one ARM64 Image/modules/MODPOST and modules_install build. Preserve Image, DTB, config, release, module archive, dependency/load order, ABI evidence, hashes and source/tool records. Verify PCI module and gadget closure against this build. Retain compiled outputs even if later checks fail. No historical retry, broad build or packaging. Stop at verified producer delivery or the first unresolved blocker with precise evidence.

## Userspace — active · serial identity and compatibility review

On `razr/userspace` at 30ca68eb, handoff only. This is independent of the kernel build. Compare the existing single-function ACM configfs descriptors and Linux readiness transcript with the [pinned serial gadget](https://github.com/Drzet/linux/blob/7f3865ee17c37146e183a45cd8ff2b6c59d0e9ce/drivers/usb/gadget/legacy/serial.c), its donated ID restrictions, configfs defaults and Microsoft USB serial matching rules. Verify whether an authorized compatible identity exists for this exact bench use. Do not assume permission from a numeric constant. Give a specific alternative or explicit missing authorization if unresolved. Never borrow Motorola or fixture IDs.

Deliver the minimum descriptor and boot argument contract, Windows enumeration checks, any needed configfs changes and a distinct Linux success transcript. Keep shell disabled. Do not change the prototype, assign real identifiers, build or touch the phone. Report any issue requiring a kernel option promptly.

## Coordinator

Review delivered kernel and project SHAs, CI logs and actual artifacts before assigning one matching initramfs, QEMU and unsigned RAM-image packaging step. Require a resolved identity before device use. Preserve stock-return requirements. USB, Power, Display, DP, GPU, wireless, VPU and charging remain paused unless a specific dependency is assigned. Both active owners report main revision, delivery SHA, changes, tests and remaining limits.
