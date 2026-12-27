# Oneli watchdog status, one question only

**Unreleased. The owner runs nothing before coordinator review.** [Assignment](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8132006948) · [stock module and boot log](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8131942892) · [discovery evidence](../flip-battery/trial/watchdog.md)

## What to review

[status.patch](status.patch) adds two files to an empty external module directory. No shared Kbuild, DT or kernel changes. Kernel baseline [6ae44419](https://github.com/Drzet/linux/commit/6ae444199945eae07c5e3dccec9b9e6ed33e8dd1), target the installed margay3. The only entry is module init. It checks the root compatible, asks status once with seven zero arguments, logs the defined low 32 bits of a0–a2 in hex and returns -ECANCELED even on success. Another board returns -ENODEV before the call. No alias, device, timer, retry, version change or charger access.

The [out-of-line SMC wrapper](https://github.com/Drzet/linux/blob/252b9e4b512f0001fa868350b90e5f95ec2a7876/arch/arm64/kernel/smccc-call.S) uses a normal function boundary. This allows the SMCCC 1.0 caller-saved registers to change. The [generic driver's probe](https://github.com/Drzet/linux/blob/252b9e4b512f0001fa868350b90e5f95ec2a7876/drivers/watchdog/gunyah_wdt.c#L168-L202) uses the 1.1 macro and stops the timer. It is never loaded by this recipe.

[status](status) has separate build and once gates. No released-status file is supplied. After review, the coordinator alone can record the authorised step names with the digest printed by `bash status review` in this directory. Each line consists of `build` or `once`, one space and the digest. The digest binds the patch and wrapper. An approval of source alone releases neither step.

## Owner instructions only after explicit release

Use the reviewed checkout on cat5. The build uses the retained margay3 output and Module.symvers. It compares the build ID, release and installed image record, builds only this external module and checks vermagic and the wrapper call relocation. No phone connection during build.

```sh
bash ~/oneli/razr2022_nuc/tools/native-shell/optional/flip-status/status build
```

For the separately released load, be present, save and close work, and use the usual cat5 USB connection. [INFERRED] Stock uses this query, but an unexpected firmware response could still freeze or reset the phone. The wrapper reserves the single attempt persistently on cat5 **before connecting**, even if the connection fails. It uses the existing margay3 transport, checks the running release, build ID, compatible, module hash and absence of an earlier result, then requests one insertion from /run.

```sh
bash ~/oneli/razr2022_nuc/tools/native-shell/optional/flip-status/status once
```

**If the phone resets, start it normally and report the reset. No second try.** For a freeze, lost session, preflight failure, missing line or unexpected success, stop and report exactly what happened. Never remove the attempt marker or retry manually. If the connection survives, report the single `oneli-wdt-status:` line and any insertion error on #58. Do not post a whole kernel log.

## Read the result

An insertion error such as “Operation canceled” is intentional. Only the new kernel log line shows that the call returned. The shell wrapper can therefore finish successfully even though insmod reports an error.

| a0 in hex | Meaning |
|---|---|
| 00000000 | Status returned successfully. Interpret a1 and a2 below. This cannot establish reset behaviour. |
| ffffffff | Unsupported or unimplemented. No usable status returned. |
| 00000001 | Invalid argument. Stop without changing arguments. |
| 0000001e or 0000001f | Denied or busy respectively under Motorola's published error definitions. |
| Any other nonzero value | Other error or unknown ABI. Preserve the raw line and disregard a1 and a2. |

On success, a1 bit 0 indicates enabled when set and disabled when clear. Bit 31 indicates reported expiry. Treat any other bits as uninterpreted. a2 is elapsed time since the last pet in milliseconds under the Linux interpretation. It is not the configured timeout. With a disabled timer it may be stale. If already enabled, ownership is unknown. Leave the timer alone in every case.

[Motorola status fields](https://github.com/MotorolaMobilityLLC/kernel-msm/blob/9511d6b2dc469e5bd836992e3bdd6d19ace112e0/drivers/virt/gunyah/gh_virt_wdt.c#L223-L240) · [error definitions](https://github.com/MotorolaMobilityLLC/kernel-msm/blob/9511d6b2dc469e5bd836992e3bdd6d19ace112e0/include/linux/gunyah/gh_errno.h) · [Linux time conversion](https://github.com/Drzet/linux/blob/252b9e4b512f0001fa868350b90e5f95ec2a7876/drivers/watchdog/gunyah_wdt.c#L113-L124)

## Verification and way back

Offline patch application and GCC 14.2 ARM64 object compilation passed with W=1 and KCFLAGS=-Werror on prepared 7.3.0-rc6-g58b422e28cb2. The OF and SMCCC headers matched margay3 by blob ID. Disassembly shows one gated call to __arm_smccc_smc. Stubbed host checks covered wrong board, success, unsupported status, formatting and both error exits. Shell fixtures with dummy tools checked closed gates, handoff and duplicate refusal. No actual module link against cat5, phone operation or firmware response was tested.

No install, flash, automatic load or boot change. Failed init discards the module. The temporary phone copy is removed on shell exit or lost on reboot. The kernel can retain an out-of-tree taint until a normal restart. Keep the cat5 attempt marker under ~/oneli/private/flip-status. The local .ko and record may be discarded after review. No hang or charging test is part of this procedure.
