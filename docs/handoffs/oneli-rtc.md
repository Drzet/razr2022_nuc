# PMIC clock · 25 December 2026 · optional package, not tested on hardware

**Used by the next desktop kernel, see [oneli-in2.md](oneli-in2.md).** Since then: the service leaves at once on a kernel without the clock, `clock-service` installs and removes it (instead of the command below), 16 test cases instead of 10.

**Problem.** The time is lost at power-off. On the phone (7.3.0-rc6-dpdiag-iris3-cover3-camera3-in1) `rtc@6100` is `disabled`, there is no `/dev/rtc*`, and `timedatectl` shows `RTC time: n/a`. The time comes from the network, `rtc-pm8xxx.ko` is already installed.

**Enabling the node alone makes it worse.** Read in `Drzet/linux` 6ae44419, `rtc-pm8xxx.c` and `rtc/class.c`:

- Without `allow-set-time` or an offset cell, `set_time` returns -ENODEV and `read_time` gives the bare counter.
- With `CONFIG_RTC_HCTOSYS=y` (the current build) the kernel copies that counter to the system time when the driver loads. That is a date near 1970, unless the counter was set to the real time before [INFERRED].

**Package**, in `tools/native-shell/optional/rtc`. The default build is unchanged.

| File | Purpose |
|---|---|
| `0001-oneli-rtc.patch` | Enables the node, one property |
| `options.sh` | The monitoring build plus the patch and `CONFIG_RTC_HCTOSYS=n`, release name iris3-rtc1 |
| `oneli-rtc` | Keeps the offset between counter and real time in `/var/lib/oneli-rtc/offset`. Saves only while the time comes from the network, only ever moves the clock forward |
| `oneli-rtc.service`, `oneli-rtc-save.*` | Restore early at start, save 3 minutes after the start and then every 30 minutes |
| `test-rtc.sh` | 10 cases against stand-in files |

An offset in PMIC memory (SDAM) would need no service, as on sc8280xp-crd. No free SDAM cell is known for this phone, so none is used. Do not guess one.

**Checked, on the phone but without installing anything:** test-rtc.sh passes. The patch applies after the 18 default and 10 monitoring patches. It also applies on top of all 46 patches of the camera build (astra/cover3-camera, `camera/options-desktop.sh`). The device tree before and after differs only in `status` of `rtc@6100`. The options survive `olddefconfig`, `drivers/rtc/` compiles. **Not done:** full build, start on the phone, a power-off.

**Before use**

- `options.sh` starts from the monitoring build in main, without camera. For the installed camera build add the patch and `CONFIG_RTC_HCTOSYS=n` to its own list.
- Shared DTS: AGENTS.md allows no shared DTS changes in this round. The owner asked for this one, it stays optional until boot and Astra agree.
- [INFERRED] The driver also asks for the alarm interrupt. If the firmware keeps it, the probe fails and there is no `/dev/rtc0`, everything else stays as today. `qcom,no-alarm` would be the next try.

**Install the service** (root, on the phone, from this directory; harmless on a kernel without the clock):

```
install -m 755 oneli-rtc /usr/local/sbin/ && install -m 644 oneli-rtc.service oneli-rtc-save.service oneli-rtc-save.timer /etc/systemd/system/ && systemctl daemon-reload && systemctl enable oneli-rtc.service oneli-rtc-save.timer
```

**Hardware test.** RAM boot first, with the recovery computer attended.

1. `cat /sys/class/rtc/rtc0/name` starts with rtc-pm8xxx. `since_epoch` read twice, 10 s apart, grows by 10. The system time did not jump.
2. With network: `oneli-rtc save`, then `oneli-rtc` shows both times within 2 s.
3. Power off for 10 minutes, start without network: the time is right within a few seconds. `journalctl -b -u oneli-rtc` says how far it moved.

**Stop** if the counter stands still or restarts at a power-off: then the clock cannot help, revert to the installed build.
