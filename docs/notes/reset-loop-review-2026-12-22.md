# Reset loops: document review, 22 December 2026 (morning)

Offline review of all project notes, the status history and the exact sources (kernel 6ae44419 + default patches, systemd v257). No new boots. Labels: [VERIFIED] = read in source or notes, [INFERRED] = hypothesis.

**Current instructions.** Use section 6 for the owner test order and the [completed preparation](../handoffs/oneli-cold-start-prep-2026-12-22.md) and [current queue](../NEXT_TASKS.md) for readiness. Sections 1–5 preserve the original review.

## 1. Early kernel times in the journal are not real times [VERIFIED in source]
- Debian 13's systemd 257 ignores the kernel's own timestamp when it displays the journal (`source_monotonic = NULL;` in `logs-show.c`, still in v257.8 and v257.9). `journalctl -o short-monotonic` prints the moment journald stored the line. systemd 255 behaves differently.
- Everything the kernel logged during the ramdisk is therefore stamped with journald's start, about 11-13 s. This explains the "~12.7 s offset" and the kernel command line at 12.73 in the 19 Dec 22:45 findings.
- Affected conclusions:
  - "Bluetooth is set up a second time in Debian at ~11-12 s": may be the ramdisk setup, replayed into the journal. The source still predicts a second setup once `bluetoothd` powers the controller on (auto-off after 2 s, non-persistent setup), but its time is unknown.
  - "The failed boot ends at 11.23 s during PCIe0 link setup" (the `pwrseq` lead) and "the timeout only delayed the crash" (16.7 s to 11.23 s): these may only show how far the replay had been written to disk.
- The real time is stored in `_SOURCE_MONOTONIC_TIMESTAMP`:

```
journalctl -b -1 -k -o json --no-pager | python3 -c '
import sys, json
for l in sys.stdin:
    e = json.loads(l); m = e.get("MESSAGE")
    if isinstance(m, str) and "_SOURCE_MONOTONIC_TIMESTAMP" in e:
        print("%10.3f  (logged %8.3f)  %s" % (int(e["_SOURCE_MONOTONIC_TIMESTAMP"])/1e6, int(e["__MONOTONIC_TIMESTAMP"])/1e6, m))'
```

## 2. The reset signature does not point to a kernel panic
- The notes record `CONFIG_PANIC_TIMEOUT=0` and no `panic=` (16 Dec): a panic hangs. Not yet checked on the current build (`cat /proc/sys/kernel/panic`).
- There is a precedent on this phone. The mid-December native resets gave the same `0x4000` / `reboot` with no log. The confirmed cause was a forbidden access to secure GPIOs 28-31 and 36-39 (note 16-e), i.e. a reset by firmware.

## 3. New candidate: power votes dropped when the last clock driver loads [INFERRED]
- Mechanism C from note 16-c: `rpmhpd_sync_state` drops every unclaimed RPMh power domain to 0 once all consumers have probed.
- It was ruled out on 16 Dec only because `camcc-sm8450` and `videocc-sm8450` were never loaded. Compiled DT with today's patches: they are the only two RPMh power-domain consumers that the ramdisk does not load.
- Both are in the kept module list and not in the 68-module boot subset. With the full set, Debian's udev should load them during start-up. That matches "421 loops, 68 is stable" and the timing window. They also gate the GCC clock controller, together with PCIe0.
- Against: it should also happen in boots that ran fine (5/5 reboots). So it would need a second condition, such as a different state after a cold start.
- Confounder: blocking `pci_pwrctrl_pwrseq` keeps PCIe0 from probing, so it also holds back the GCC part. A clean `pwrseq` test would not separate the two.
- Test without a flash (camera and video clocks have no user in the default build): `install camcc_sm8450 /bin/false` and `install videocc_sm8450 /bin/false` in `/etc/modprobe.d/`, 3 cold starts.

## 4. Other points
- `pci-pwrctrl-pwrseq`, `hci_uart` and `btqca` are all in the 68-module set. If its 2/2 clean starts were cold, neither Bluetooth nor `pwrseq` alone explains the loops. Whether they were cold is not recorded.
- 19 Dec already tested Bluetooth: 3/3 clean with it blocked, a late manual load survived, then 40 s delay, then the ramdisk start (21:41). The failures were "first boot after charging mode or a flash", then stable: the same pattern as today's cold starts.
- Only S2E and L7E are exclusive to the radio. S10B, S11B, S12B and S1C also feed USB, UFS or PHY supplies, so they do not simply switch off with Bluetooth.
- Patch 0008 (WLAN_EN held high) came from a note-h failure seen before the MSI fix 0014, so it can be re-tested without the hold later. The Xiaomi thor port uses the same hold.

## 5. Original proposal (superseded by section 6)
1. Existing logs with real kernel times (section 1): one looped cold start, one clean one.
2. Were the 68-module starts and bisect 1 cold or warm?
3. Block `camcc_sm8450` + `videocc_sm8450`, 3 cold starts.
4. Then `pci_pwrctrl_pwrseq`, then the 30 s pause (`claude/handoff-delay`, c9dbaf6).

## 6. Coordinator follow-up · Astra · 22 December 2026

**Decision.** Reconstruct the timeline before changing drivers. Investigate power-domain synchronization ahead of Bluetooth. The evidence does not identify a root cause. This source review sets the shared test order. No new handset results.

The [no-internal-audio results](https://github.com/Drzet/razr2022_nuc/blob/7f6612e6842626d886f27bbd9b9e4746c4dbce49/docs/native-status.md) distinguish five clean warm reboots from two cold starts that both looped before settling. The earlier two clean 68-module starts and three clean blacklist starts lack confirmed start types. Keep those observations separate. A module present in an archive may never load or bind.

### What the source establishes

- [systemd v257 kmsg ingestion](https://github.com/systemd/systemd/blob/v257/src/journal/journald-kmsg.c#L257) retains the kernel timestamp in both `_SOURCE_BOOTTIME_TIMESTAMP` and the historical `_SOURCE_MONOTONIC_TIMESTAMP`. [Short-format display](https://github.com/systemd/systemd/blob/v257/src/shared/logs-show.c#L509) discards the source monotonic value for this calculation. Recheck the apparent second Bluetooth setup, the PCIe event at 11.23 s and the supposed five-second shift after the audio patches. The last persisted message cannot establish the instant or cause of a reset.
- [rpmhpd_sync_state()](https://github.com/Drzet/linux/blob/6ae444199945eae07c5e3dccec9b9e6ed33e8dd1/drivers/pmdomain/qcom/rpmhpd.c#L1193) requests zero for disabled domains and retains a floor for enabled ones before aggregation. A zero request does not prove a physical rail lost power. [INFERRED] A cold-start dependency missing from the device tree could become visible when Linux withdraws an earlier power request. CAMCC and VIDEOCC are candidates for changing that timing. Their role remains unproven.
- The pinned [GCC driver](https://github.com/Drzet/linux/blob/6ae444199945eae07c5e3dccec9b9e6ed33e8dd1/drivers/clk/qcom/gcc-sm8450.c) declares no driver-level `sync_state` callback. Do not assume the GCC mechanism proposed in section 3. Blocking PCIe sequencing still changes probe order and timing.

### Shared test order · 22 December

This order supersedes section 5 and [the ports review, section 8](https://github.com/Drzet/razr2022_nuc/blob/217f186/docs/notes/sm8475-ports-review-2026-12-22.md#8-suggested-order). Owner runs hardware tests. Use e929714 without internal audio or Iris as the baseline. Keep dock, power-off procedure and firmware fixed. Restore baseline between comparisons. For each variant stop at the first reset, preserve logs and check slot retry margin before proceeding. Otherwise screen up to three independent cold starts. Automatic retries and warm reboots do not count. If clean, repeat the original control before attributing an effect. Pause the sequence to isolate any reproducible difference.

1. Compare one failed cold boot with one clean cold boot using section 1 and the ramdisk log. Select by boot ID, record the image and module stamp, and compare source time with journal receipt time. Count distinct Bluetooth setup messages by source time. If only a warm control exists, label it. Record the current `/proc/sys/kernel/panic` value. Search retained audio-enabled failed boots separately for Servreg ACK timeouts, fatal errors, watchdog and recovery messages. Missing tails are inconclusive.
2. On an existing successful boot, read the power provider's synchronization flag and confirm which clock drivers actually bound. Preserve the full paths. Read only. Writing the flag can trigger synchronization.

```sh
for f in /sys/bus/platform/drivers/qcom-rpmhpd/*/state_synced; do [ -r "$f" ] && printf '%s %s\n' "$f" "$(cat "$f")"; done
```

The [driver core](https://github.com/Drzet/linux/blob/6ae444199945eae07c5e3dccec9b9e6ed33e8dd1/drivers/base/core.c#L1220) sets the flag when queuing the callback. A [readback](https://github.com/Drzet/linux/blob/6ae444199945eae07c5e3dccec9b9e6ed33e8dd1/drivers/base/dd.c#L580) of 1 cannot establish callback success, timing or a voltage change. A 0 means synchronization was still pending at that observation. Missing output is inconclusive. Check for [forced synchronization on timeout](https://github.com/Drzet/linux/blob/6ae444199945eae07c5e3dccec9b9e6ed33e8dd1/drivers/base/core.c#L1867) and pending-consumer messages.

3. On the same no-internal-audio baseline, with Iris disabled, temporarily exclude CAMCC and VIDEOCC together. Keep Bluetooth, Wi-Fi, dock state and power-off procedure fixed. Confirm both exclusions took effect. Record the first attempt of each cold start separately from its automatic retries. Stop on a reset and preserve evidence. If three cold starts succeed, restore one driver at a time and compare flags before attributing causality. If the flag still reaches 1 with both excluded, that trial did not hold synchronization back indefinitely.
4. Restore the baseline before trying the [30-second pre-systemd pause](https://github.com/Drzet/razr2022_nuc/commit/c9dbaf6a1b44f35175e35035a006bc8ad7e35ad5). A reset during the pause precedes Debian startup. A similar delay from handoff to reset implicates work around or after handoff. A clean start suggests timing sensitivity. None identifies a specific driver.
5. If still unresolved, isolate PCIe power sequencing first, then separately defer Bluetooth setup. Verify actual probe times. [Patch 0008](../../tools/native-shell/patches/0008-oneli-wlan-en-hog.patch) holds WLAN_EN high. Blocking `pci_pwrctrl_pwrseq` cannot establish radio power-off. If the reset preceded Debian, skip changes that only affect later events.
6. **Conditional radio build.** Proceed only if sequencing changes the outcome reproducibly or source-time evidence implicates radio bring-up. Check actual rail consumers and enable order first. Keep 0008 and voltage limits unchanged. Test only the five always-on constraints from section 3 of the ports review as a group. Four rails are shared (section 4 above). A clean result warrants narrowing the set and checking Wi-Fi, Bluetooth and power consumption. It cannot prove WLAN causation or that rails rose before GPIO80. [INFERRED] Early enable is plausible. Zeus reported a link issue, with no documented reset.
7. **Watchdog last.** Check the final kernel config and device registration first. Reconsider a watchdog-only build if resets track a fixed time from power-on across the pause or independent evidence indicates an inherited timer. The reported reset reason differs from the prediction. Avoid unrelated DT, GPU or logging changes in these comparisons.

### Separate audio decision

Optional 0036 was reviewed and compiled with a substitute configuration. Reconsider it only if evidence implicates service-up acknowledgement. Defer its handset trial until the cold baseline is repeatably stable. The 00:30 audio trial still looped with 0031–0034. Those patches did not change PDR acknowledgement order. The e929714 baseline lacks APR, so the proposed q6apm deadlock cannot explain its cold loops. Compare a matched audio-enabled 0031–0034 control with only the acknowledgement change added. Keep recovery enabled. Disabling it can lose battery and charging telemetry and is outside this sequence. Restore normal clock loading before Iris or GPU work.
