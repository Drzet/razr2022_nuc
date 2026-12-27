# Flip battery, disabled 300 mA revision

[Review A–D](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8130664834) supersedes the corresponding [earlier settings](../review/README.md). This directory is the entry point for this revision. The older recipes and their pinned files remain unchanged. No shared DTS, kernel config or service changes.

## Recovery alone (D)

**Recovery blocked.** [E on margay3](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8131240219) found no gunyah-wdt platform device and no registered watchdog. [SCM discovery](https://github.com/Drzet/linux/blob/252b9e4b512f0001fa868350b90e5f95ec2a7876/drivers/firmware/qcom/qcom_scm.c#L2497-L2538) registers the platform device independently of CONFIG_GUNYAH_WATCHDOG. Enabling the driver alone cannot supply the missing device. The cause is unresolved. Panic settings cover a kernel that reaches panic, leaving a silent hang uncovered. Keep the following fragment for review only.

Use only this directory's recovery.config as the optional fragment for the first build. It selects Gunyah, panic on oops and a five-second restart delay. It adds no lockup or workqueue panic. It is independent of patches 1–6. The earlier [PID 1 drop-in](../review/70-flip-watchdog.conf) requests 30 seconds separately. Selecting the driver alone does not arm it.

The baseline omits CONFIG_WATCHDOG_SYSFS. This check_recovery.py checks the two panic values, the watchdog0 platform parent, driver binding and PID 1 descriptor link. It never opens a watchdog or a descriptor. Missing metadata fails the check. It cannot verify the timeout, ongoing pings, reset, rearming after resume or CE_N level.

## Power policy (A and B)

* A negative main current or lost USB budget during charging stops it immediately. [INFERRED] Three minutes is the chosen minimum delay. After it expires all ordinary checks must pass again. Three restarts are allowed per connection. After the fourth dip both USB and charger VBUS must report disconnected. Read errors and sleep do not reset this counter. Rebinding loses the in-memory history. Frequent dips can still exhaust the attempts.
* Patch 6 leaves the client disabled and omits power permission. With permission requested, patch 5 requires exactly one 300000 µA cell. Other limits and missing values fail probe after inhibit. The driver caps both fast charge and input at 300 mA before programming and retains lower limits. Tests check FCC code 5 and input code 2. This limits the programmed settings only. Charger reset and actual current remain outside that guarantee.
* The [monitor patch](../review/monitor.patch) remains separate. Even including the DTS fragment requests physical CE_N high at PMIC registration. Binding writes inhibit. Neither is released.

## Offline checks (C)

From this directory run `python3 check.py` and `python3 -B test_recovery.py`. For the single object and scratch DT use `python3 check.py "$KERNEL_SOURCE" "$PREPARED_OUTPUT" "$BOARD_DIRECTORY"` with the matching ARM64 cross environment. The checker applies the six hashes in series.sha256 in order to disposable copies of the affected files from the [kernel base](https://github.com/Drzet/linux/commit/6ae444199945eae07c5e3dccec9b9e6ed33e8dd1). The board directory supplies [margay3](https://github.com/Drzet/linux/commit/252b9e4b512f0001fa868350b90e5f95ec2a7876) DTS and includes.

Host policy, register and 116 injected single-operation failures passed. Recovery fixtures passed. GCC 14.2 compiled oneli_flip.o with W=1 and KCFLAGS=-Werror against prepared ARM64 7.3.0-rc6-g58b422e28cb2. The margay3 board plus disabled fragment compiled and round-tripped with dtc. A separate unsuppressed comparison gave the same 24 warning lines as the board alone. No kernel build, module link, boot or phone test.

Discard scratch copies to undo. Keep the original kernel, DT, monitor and manager settings together. Kernel, binding and charging remain subject to coordinator release.
