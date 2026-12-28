# First expiry attempt · spent, do not run

Historical record only. Emergency remount caused an ext4 error. Never repeat this procedure. See [the separate proposal](split/README.md).

## One supervised attempt after release only

**Owner:** save work, close programs, disconnect dock and charger, have oneli-local start the block once and watch for up to one minute. Keep the phone awake. No retry, even after a disconnect.

**Coordinator:** [one release](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8135871766) covers build, load and expiry together. There is no release file in this revision. Only the coordinator can record a line consisting of `restart`, a space and the digest from `bash build review` in released-restart. Approval of the source alone does not authorise a trial.

**oneli-local, before starting:** take one read-only look at this boot. Review the complete current boot kernel log, including early SCM messages. **Stop on `failed to set download mode`**, unavailable or incomplete evidence, SDI failure or a conflicting dump request. The coordinator reports `qcom_dload_mode.name=mini` on stock. An off request alone cannot establish that margay3 cleared the previous setting. Check boot arguments and reason, active slot A, remaining tries, no watchdog feeder or runtime watchdog request, no pending sleep or shutdown, no disk-backed swap or other writable persistent volume. Stop on doubt. No device open, setting change or marking service. Do this before the block, not while it runs.

**cat5, after approval:** from the reviewed checkout, print the single block. The helper reprints the same verified block if needed for transfer. This never authorises a second run. Give only its complete standard output to oneli-local. The module and worker go to /run. No USB or SSH session is needed for execution.

```sh
bash ~/oneli/razr2022_nuc/tools/native-shell/optional/flip-watchdog/for-phone
```

**oneli-local:** run the block locally once. It starts a transient system service with no automatic restart. Once systemd accepts it the launching session can disappear. A service-start message alone does not mean the timer armed. If there is no restart, report the service result from `journalctl -b -u oneli-wdt-58.service --no-pager` when accessible. Report only the relevant lines. Never delete the marker or relaunch.

**After a restart:** use this cat5 command to print the second, read-only phone block for oneli-local.

```sh
bash ~/oneli/razr2022_nuc/tools/native-shell/optional/flip-watchdog/for-phone after
```

Pass requires one unassisted restart around the 10 s deadline, changed boot ID, margay3, [watchdog reason 0x8000](../../../../docs/HARDWARE.md) and a normal desktop confirmed by the owner. A fallback reboot, manual recovery, loop, missing reason, generic 0x4000 or disconnect alone does not pass. Report once on #58. No systemd feeding, kernel integration or charging follows automatically.

## What runs and how it stops

1. [Worker](restart.py) checks the board, release, build ID, module hash, off setting, absence of another watchdog and slot A's current successful, active and bootable state. The installed slot tool runs with an empty environment, no write option and no test overrides. A mismatch stops before insertion.
2. An exclusive persistent marker at /var/lib/oneli-wdt-restart-58 records the original boot ID. Sync before load. Only an idle module that passed the off check can register. Verify the new watchdog0 device number and permit path. Before remount a failed device check requests idle unload. A used marker blocks all repeats.
3. Sync and request emergency read-only remount with SysRq u. [Linux schedules the remount asynchronously](https://github.com/Drzet/linux/blob/252b9e4b512f0001fa868350b90e5f95ec2a7876/fs/super.c#L1155-L1192). Wait up to eight seconds for the ext4 root superblock to report ro after the separator in mountinfo and for statvfs to confirm read-only. The per-mount flag can remain rw. No permission if either check fails.
4. The same Python thread writes the one-use permit and opens watchdog0. The module feeds once. Keep the descriptor open for 30 s without feeding. No induced kernel lockup. If still running, WDIOC_SETOPTIONS with WDIOS_DISABLECARD invokes the [driver's checked disable](watchdog.patch). A successful stop includes firmware off readback. On failure assume armed. From the remount attempt onward every surviving path requests an orderly restart, including failed remount, failed start and failed disarm. The shutdown notifier provides the final disarm attempts. No return to a writable desktop without reboot. If the service dies or reboot fails, use the manual recovery below.

## If it does not return

If stuck in a dump, download mode or a dark unresponsive state, disconnect USB, charger and dock. Hold Power alone for about 30 seconds, release when it restarts or switches off, then start normally if needed. [Motorola's frozen-phone procedure](https://help.motorola.com/hc/5506/13/esm/en-us/FP1708214245.html) and the [project recovery guide](../../../../docs/RECOVERY.md) support the long press. [INFERRED] This is the first manual escape to try. A forced exit specifically from this bootloader's dump mode has not been demonstrated. If it stays stuck, loops or lands in fastboot, stop and report the observed screen or USB state. No flashing, dump extraction, slot changes or second attempt. A manual reset can replace the original boot reason.

## Dump risk

**Can the phone enter a dump instead of restarting? Yes, that remains possible.** A watchdog bite skips orderly shutdown. The kernel controls a dump request. Boot firmware decides what actually happens. The previous status result proves neither expiry nor a usable way out of firmware dump mode.

## Evidence before deciding

* The archived stock vendor_boot.img DT index (SHA-256 of image `1c27e22565f6f50919812bfcb5254cea2f3b629d98f5c26a7b54f5ece452036e`) has two base trees. Both contain qcom,dload-mode, an XBL ramdump reservation, IMEM dump type, diagnostic download and minidump nodes. Neither proves a selected mode. The four indexed dtbo.img overlays did not supply a watchdog or dump node by name or compatible. The [installed watchdog evidence](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8131942892) identifies the virtual calls. It does not establish XBL policy.
* Motorola's published [Waipio config](https://github.com/MotorolaMobilityLLC/kernel-msm/blob/9511d6b2dc469e5bd836992e3bdd6d19ace112e0/arch/arm64/configs/vendor/waipio_GKI.config#L152-L153) selects the download-mode module and enables its default switch. Its [driver](https://github.com/MotorolaMobilityLLC/kernel-msm/blob/9511d6b2dc469e5bd836992e3bdd6d19ace112e0/drivers/power/reset/qcom-dload-mode.c#L335-L351) also selects full, mini, both or none by name. [Emergency download](https://github.com/MotorolaMobilityLLC/kernel-msm/blob/9511d6b2dc469e5bd836992e3bdd6d19ace112e0/drivers/power/reset/qcom-dload-mode.c#L282-L293) is a distinct request. No evidence that expiry necessarily selects EDL.
* On margay3 the controlling Linux setting is [qcom_scm.download_mode](https://github.com/Drzet/linux/blob/252b9e4b512f0001fa868350b90e5f95ec2a7876/drivers/firmware/qcom/qcom_scm.c#L3145-L3185), a zero-initialised value (off) unless overridden. The [DT](https://github.com/Drzet/linux/blob/252b9e4b512f0001fa868350b90e5f95ec2a7876/arch/arm64/boot/dts/qcom/sm8450.dtsi#L488) supplies the address. [SCM](https://github.com/Drzet/linux/blob/252b9e4b512f0001fa868350b90e5f95ec2a7876/drivers/firmware/qcom/qcom_scm.c#L570-L588) programs bits 5:4. The [probe](https://github.com/Drzet/linux/blob/252b9e4b512f0001fa868350b90e5f95ec2a7876/drivers/firmware/qcom/qcom_scm.c#L3347-L3358) also requests watchdog debug and SDI disable when off. It ignores the SDI return code. A clean shutdown clears the dump request, a bite cannot rely on that. The sysfs string is requested policy, not hardware readback.
* [Slot metadata](../../ab-mark-successful) uses bits 51–53 for remaining tries, 54 for success and 55 for unbootable. The [boot service](../../deb-ab) marks success without replenishing tries. [INFERRED] A marked-successful slot A normally spends no retry on the next boot. An unconfirmed A spends one on a boot attempt. The reset itself does not separately debit a second try. Exhaustion can leave the phone in fastboot. Do not assume a fresh count or that the service succeeded. No writes to slot metadata in this test.
