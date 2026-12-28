# Where watchdog discovery stops on Oneli

[Assignment](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8131298075) · [running margay3 result](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8131240219) · [installed modules and boot log](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8131942892)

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

## Where margay3 returns

[SCM discovery](https://github.com/Drzet/linux/blob/252b9e4b512f0001fa868350b90e5f95ec2a7876/drivers/firmware/qcom/qcom_scm.c#L2932-L2973) runs from [SCM probe](https://github.com/Drzet/linux/blob/252b9e4b512f0001fa868350b90e5f95ec2a7876/drivers/firmware/qcom/qcom_scm.c#L3377), independently of CONFIG_GUNYAH_WATCHDOG.

[oneli-local](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8131942892) found the PSCI log line `SMC Calling Convention v1.0` and the QSEECom skip message on margay3. The following source path was checked independently.

1. [PSCI](https://github.com/Drzet/linux/blob/252b9e4b512f0001fa868350b90e5f95ec2a7876/drivers/firmware/psci/psci.c#L643-L664) defaults to 1.0 and only initialises the SMCCC conduit when it obtains 1.1 or later. The log records the effective version. It cannot distinguish an unsupported version query from an explicit 1.0 response.
2. [SMCCC](https://github.com/Drzet/linux/blob/252b9e4b512f0001fa868350b90e5f95ec2a7876/drivers/firmware/smccc/smccc.c#L44-L82) returns NONE below 1.1. The [invoke macro](https://github.com/Drzet/linux/blob/252b9e4b512f0001fa868350b90e5f95ec2a7876/include/linux/arm-smccc.h#L680-L722) then returns NOT_SUPPORTED locally without executing SMC or HVC. The UUID helper returns false.
3. [INFERRED] Assuming this source matches the boot and SCM reached the watchdog initialiser after QSEECom and QTEE, the UUID was never queried. SCM returns before it checks competing DT nodes or attempts registration. A different UUID is unnecessary to explain E. The separate Qualcomm SCM convention log does not select the generic SMCCC conduit.

Both vendor_boot slots contain gh_virt_wdt.ko in modules.load. oneli-local found both compatibles and all four IDs above with direct SMC and no identity check in its probe. The stock base trees and DTBOs lack the matching watchdog node. [INFERRED] The archived live directory is consistent with a boot-time addition. Module presence does not establish successful binding or reset.

## Review boundary

The existing log resolves the discovery question sufficiently to skip a diagnostic boot. Keep the global SMCCC version unchanged. No forced binding. Any Oneli-specific compatibility proposal must first separate observation from the Linux probe's timer stop and receive coordinator review before any phone call. Firmware responses, timer ownership and restart remain unverified.

## Optional logging patch, no longer needed for this boot

[scm-observe.patch](scm-observe.patch) is separate from all seven charger patches. It logs discovery disabled, UUID unavailable or different, a competing compatible, registration rollback or success. The existing registration error remains. It preserves the existing UUID query and adds no call to the hypervisor, timer driver or registers. No UUID or register contents are logged. A successful registration message with an absent device would point to later teardown. No message at all would require checking log coverage and SCM probe.

Patch application checked at 6ae44419 and margay3. The base ARM64 qcom_scm.o compiled alone with GCC 14.2, W=1 and KCFLAGS=-Werror. The object contains one call site for arm_smccc_hypervisor_has_uuid. No kernel or device test. Omit the standalone patch to undo. No change to discovery or binding is proposed before independent review.
