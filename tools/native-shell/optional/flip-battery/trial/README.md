# Flip battery, disabled 300 mA revision

[Review A–D](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8130664834) supersedes the corresponding [earlier settings](../review/README.md). This directory is the entry point for this revision. The older recipes and their pinned files remain unchanged. No shared DTS, kernel config or service changes.

## Recovery alone (D)

**Recovery blocked.** [E on margay3](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8131240219) found no gunyah-wdt platform device and no registered watchdog. [SCM discovery](https://github.com/Drzet/linux/blob/252b9e4b512f0001fa868350b90e5f95ec2a7876/drivers/firmware/qcom/qcom_scm.c#L2932-L2973) registers the platform device independently of CONFIG_GUNYAH_WATCHDOG. Enabling the driver alone cannot supply the missing device. [INFERRED] The [boot log and installed module evidence](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8131942892) explain why Linux skips the UUID query. Firmware watchdog support remains unverified. Panic settings cover a kernel that reaches panic, leaving a silent hang uncovered. Keep the following fragment for review only.

The optional recovery.config now contains only panic on oops and a five-second restart delay. It does not depend on the flip driver. The separate [watchdog investigation](watchdog.md) covers discovery. Leave the earlier PID 1 drop-in aside.

The check_recovery.py option `--panic-only` checks only the two sysctls. The default check still requires watchdog0 binding and PID 1 ownership and will fail on the reported margay3 system. Neither check opens a watchdog or demonstrates a reset.

## Power policy (A and B)

* Patch 7 follows the revised A on #58. A new start needs nonnegative main current and the original USB reserve. During a running charge a negative main current or less than 200 mA spare starts one 30 s deadline. Alternating between these conditions does not extend it. A good sample clears it. At the first still-deficient sample at or after expiry, stop for at least 180 s. Three restarts are allowed. After the fourth sustained deficit both inputs must indicate disconnect. Sleep and read errors discard the active window but preserve retry history until disconnect or rebind.
* Falling headroom reduces the input limit immediately. [INFERRED] Below 200 mA spare the lowest supported active profile requests 200 mA input and 180 mA FCC during grace. This may exceed measured spare, including when it reads zero. The grant cannot increase in that cycle. Invalid telemetry, failed reads, loss of readiness, faults and temperature cutoffs bypass grace. A reported USB limit below 200 mA cannot support the profile and stops immediately.
* Patch 6 leaves the client disabled and omits power permission. With permission requested, patch 5 requires exactly one 300000 µA cell. Other limits and missing values fail probe after inhibit. The driver caps both fast charge and input at 300 mA before programming and retains lower limits. Tests check FCC code 5 and input code 2. This limits the programmed settings only. Charger reset and actual current remain outside that guarantee.
* The [monitor patch](../review/monitor.patch) remains separate. Even including the DTS fragment requests physical CE_N high at PMIC registration. Binding writes inhibit. Neither is released.

## Offline checks (C)

From this directory run `python3 check.py` and `python3 -B test_recovery.py`. For the single object and scratch DT use `python3 check.py "$KERNEL_SOURCE" "$PREPARED_OUTPUT" "$BOARD_DIRECTORY"` with the matching ARM64 cross environment. The checker applies the seven hashes in series.sha256 in order to disposable copies of the affected files from the [kernel base](https://github.com/Drzet/linux/commit/6ae444199945eae07c5e3dccec9b9e6ed33e8dd1). The board directory supplies [margay3](https://github.com/Drzet/linux/commit/252b9e4b512f0001fa868350b90e5f95ec2a7876) DTS and includes.

Host policy, register and 116 injected single-operation failures passed. Synthetic two-hour sequences with 1%, 5% and 22% dip probabilities each stayed active for 7200 samples. These use fixed USB load and independent −50 mA dips, not a phone trace. Tests also cover continuous deficits, four stops, deadline reset and immediate safety exits. Recovery fixtures passed. GCC 14.2 compiled oneli_flip.o with W=1 and KCFLAGS=-Werror against prepared ARM64 7.3.0-rc6-g58b422e28cb2. The margay3 board plus disabled fragment compiled and round-tripped with dtc. A separate unsuppressed comparison gave the same 24 warning lines as the board alone. No kernel build, module link, boot or phone test.

Discard scratch copies to undo. Keep the original kernel, DT, monitor and manager settings together. Kernel, binding and charging remain subject to coordinator release.
