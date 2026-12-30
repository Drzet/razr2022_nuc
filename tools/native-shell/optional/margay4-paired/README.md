# Normal flip kernel candidate for #58

Offline source for review, based on [merged PR #102](https://github.com/Drzet/razr2022_nuc/pull/102). Neither the released RAM session nor installed margay4 changes. No installation, release files, boot partition writes or CI. The normal recipe selects one module for both operations. It has no trial control, manual prompt or foreground feeder. Monitor and register reads remain.

## What can enable it

The normal driver inhibits first. Automatic power needs both the board authorization property and the normal boot flag. The DT here omits the former and the flag defaults false. A charging-only boot must never supply the flag. The DT's 300000 value remains the board marker inherited from #102. The policy and register guards bound charging. Never load the old standalone watchcat alongside this candidate.

Before enabling, the coordinator needs the result of the RAM session, verified boot-mode selection before probe, a driver-backed monitor instead of a second I2C owner, and independent review of CPU hotplug, reset, suspend and shutdown. Existing installed startup inhibition only runs in Debian. It provides no protection in the bootloader.

## Automatic operation

* Both USB reports must agree and readings must be fresh. After 15 s of eligibility in isolation, reserve CPU1 for private watchcat. Sample again before enabling. A power-source change inhibits first. No charge while using the pack. IRQ, telemetry failure, temperature exclusion or an expired sample can inhibit. A failed inhibit latches and is retried. A live watchdog is released only after off checks.
* Use [the merged limits](../margay4-flip3/README.md). Require at least 20 mV before connection and 10 s on the resistor before direct. Direct entry requires both measured and corrected gaps at most 400 mV. Above 400 through 800 mV enter resistor only. Stop use at 1200 mA discharge, earlier than Android's 1500 mA trip. Repeated reverse readings end use. The shared policy supplies the exact sign, temperature and protection checks.
* Wall power uses the 300 mA first three minutes, then up to 60 mA more each ten seconds under the paired and thermal limits, at most 1200 mA. A falling setting has three seconds of gauge lag allowance. The 1214 mA absolute measured ceiling always applies. No observed fast charge by the end of stage one latches off. A paired-gap pause inhibits, releases recovery after readback and waits at least 30 s plus fresh qualification. Idle samples cannot consume the 30 s running deficit allowance. The USB retry counter survives inhibition until confirmed unplug.
* Watchcat has a fixed ten-second timeout and no userspace device. A successful sample, control and readback precede each feed. The three-second expiry work remains separate. Suspend preparation inhibits before the freezer and vetoes a failed stop. Resume starts qualification over. Shutdown and removal close permission before cancelling work.
* [Board evidence](../../../../docs/evidence/flip-battery-58.md). A freeze can retain the last settings. The processor core, buses, PMIC and bootloader may fail together. The gauge averages current. The first instant of connecting the packs is unmeasured. [INFERRED] A charger reset with CE_N driven low could restore defaults above the intended current. Hardware fail-off and protection equivalent to Android remain unproven.

## Offline checks

Run `./check` here. It applies the real driver stack to temporary files, verifies the three merged source blobs, reconstructs the private core from the existing GPL driver plus the merged timing correction and private.patch, and compares it to the include in 0012. The C tests run the compiled policy and normal decisions. They combine readings from #58 with synthetic timing and current changes. They cannot validate reset, thermal response, or the physical switches.

With the ARM64 compiler in PATH and CROSS_COMPILE set, `./check "$PREPARED_ARM64_OUTPUT"` additionally compiles the single combined object with warnings as errors. No module link or kernel build. Discarding the optional recipe leaves both released configurations intact.
