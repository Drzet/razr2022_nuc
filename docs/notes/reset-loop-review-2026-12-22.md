# Reset loops: document review, 22 December 2026 (morning)

Offline review of all project notes, the status history and the exact sources (kernel 6ae44419 + default patches, systemd v257). No new boots. Labels: [VERIFIED] = read in source or notes, [INFERRED] = hypothesis.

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

## 5. Suggested order
1. Existing logs with real kernel times (section 1): one looped cold start, one clean one.
2. Were the 68-module starts and bisect 1 cold or warm?
3. Block `camcc_sm8450` + `videocc_sm8450`, 3 cold starts.
4. Then `pci_pwrctrl_pwrseq`, then the 30 s pause (`claude/handoff-delay`, c9dbaf6).
