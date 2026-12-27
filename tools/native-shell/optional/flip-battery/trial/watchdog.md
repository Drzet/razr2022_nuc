# Where watchdog discovery stops on Oneli

[Assignment](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8131298075) · [running margay3 result](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8131240219) · [installed module and existing log request](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8131353280)

**No verified reset route for a hang.** The platform device is already missing before the watchdog driver could bind. Panic recovery is separate. No phone test, hypervisor invocation or register access by flip.

## Stock route

Motorola's published [Waipio GKI config](https://github.com/MotorolaMobilityLLC/kernel-msm/blob/9511d6b2dc469e5bd836992e3bdd6d19ace112e0/arch/arm64/configs/vendor/waipio_GKI.config#L59) selects GH_VIRT_WATCHDOG as a module. The [Makefile](https://github.com/MotorolaMobilityLLC/kernel-msm/blob/9511d6b2dc469e5bd836992e3bdd6d19ace112e0/drivers/virt/gunyah/Makefile) gives gh_virt_wdt.ko. Its [probe](https://github.com/MotorolaMobilityLLC/kernel-msm/blob/9511d6b2dc469e5bd836992e3bdd6d19ace112e0/drivers/virt/gunyah/gh_virt_wdt.c#L252-L281) matches qcom,gh-watchdog or qcom,hh-watchdog and uses [qcom_wdt_core](https://github.com/MotorolaMobilityLLC/kernel-msm/blob/9511d6b2dc469e5bd836992e3bdd6d19ace112e0/drivers/soc/qcom/qcom_wdt_core.c#L943-L952) with a bark interrupt. The separate qcom_soc_wdt driver matches qcom,msm-watchdog and maps registers. Config selection alone cannot identify the active one.

The archived stock live DT directory listing contains base/hypervisor/qcom,gh-watchdog/ and base/hypervisor/qcom,gunyah-vm/. It supplies no properties for the watchdog. [INFERRED] This favours the virtual route. It does not establish who supplied the node, which compatible was present or whether the module loaded. The installed Android 14 binaries take precedence over published sources.

The [Motorola definitions](https://github.com/MotorolaMobilityLLC/kernel-msm/blob/9511d6b2dc469e5bd836992e3bdd6d19ace112e0/drivers/virt/gunyah/gh_virt_wdt.c#L14-L53) and [margay3 definitions](https://github.com/Drzet/linux/blob/252b9e4b512f0001fa868350b90e5f95ec2a7876/drivers/watchdog/gunyah_wdt.c#L14-L35) agree on fast SMC32 vendor hypervisor owner 6. The IDs below are computed from those macros, never executed.

| Function | ID | Source comparison |
|---|---|---|
| Control | 0x86000005 | Both use 3 to enable and 2 to disable |
| Status | 0x86000006 | Both read elapsed time from a2. Motorola also reports enable and expiry in a1 |
| Pet | 0x86000007 | Same function |
| Set time | 0x86000008 | Motorola sets bark and bite separately using 0xffff for unchanged. Linux supplies both together |

Matching IDs do not prove firmware support or correct timeout semantics. The vendor DT match does not require Linux's UUID test. The [Linux probe](https://github.com/Drzet/linux/blob/252b9e4b512f0001fa868350b90e5f95ec2a7876/drivers/watchdog/gunyah_wdt.c#L168-L202) issues STATUS and then **stops** the timer on successful probe. Forcing a device or binding the driver is not a read-only check.

## Three explanations for E

[SCM discovery](https://github.com/Drzet/linux/blob/252b9e4b512f0001fa868350b90e5f95ec2a7876/drivers/firmware/qcom/qcom_scm.c#L2932-L2973) runs from [SCM probe](https://github.com/Drzet/linux/blob/252b9e4b512f0001fa868350b90e5f95ec2a7876/drivers/firmware/qcom/qcom_scm.c#L3377), independently of CONFIG_GUNYAH_WATCHDOG.

1. [INFERRED] The leading candidate is the silent identity check. The recipe enables SMCCC discovery. [Linux](https://github.com/Drzet/linux/blob/252b9e4b512f0001fa868350b90e5f95ec2a7876/drivers/firmware/smccc/smccc.c#L44-L82) needs a usable SMCCC 1.1 conduit and a vendor UID matching c1d58fcd-a453-5fdb-9265-ce36673d5f14. Unsupported discovery and a different UUID both fail. Neither establishes that the watchdog service itself is missing.
2. SCM skips registration for an available qcom,kpss-wdt or arm,sbsa-gwdt. Neither compatible appears in the pinned margay3 board and its SoC and PMIC sources. [PSCI](https://github.com/Drzet/linux/blob/252b9e4b512f0001fa868350b90e5f95ec2a7876/arch/arm64/boot/dts/qcom/sm8450.dtsi#L518-L521) specifies smc. These are source findings. E searched live node names, which cannot exclude a different name or runtime fixup.
3. Platform registration failure logs “Failed to register Gunyah watchdog device”. A failed managed cleanup registration can also undo creation immediately. Missing logs cannot exclude either path. If SCM probe did not reach this code there is no discovery result.

## Review option if existing evidence is inconclusive

[scm-observe.patch](scm-observe.patch) is separate from all seven charger patches. It logs discovery disabled, UUID unavailable or different, a competing compatible, registration rollback or success. The existing registration error remains. It preserves the existing UUID query and adds no call to the hypervisor, timer driver or registers. No UUID or register contents are logged. A successful registration message with an absent device would point to later teardown. No message at all would require checking log coverage and SCM probe.

Patch application checked at 6ae44419 and margay3. The base ARM64 qcom_scm.o compiled alone with GCC 14.2, W=1 and KCFLAGS=-Werror. The object contains one call site for arm_smccc_hypervisor_has_uuid. No kernel or device test. Omit the standalone patch to undo. No change to discovery or binding is proposed before independent review.
