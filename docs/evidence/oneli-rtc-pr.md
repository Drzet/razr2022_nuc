# Optional PMIC clock: keep the time over a power-off

The PMK8350 RTC is `disabled` in the device tree, so there is no `/dev/rtc0` and the time is lost at power-off (seen on the phone, 25 December).

Enabling the node alone would make it worse. Linux cannot set this clock without `allow-set-time` or an offset cell, and with `CONFIG_RTC_HCTOSYS=y` the kernel copies the bare counter (a date near 1970) to the system time when the driver loads.

This adds `tools/native-shell/optional/rtc`:

- a one-property patch that enables the node, and `CONFIG_RTC_HCTOSYS=n`
- `oneli-rtc`, which keeps the offset in a file. It saves only while the time comes from the network and only ever moves the clock forward

The default build is unchanged.

**Checked:** 10 script cases pass. The patch applies on the monitoring set and on all 46 patches of the camera build. The device tree differs only in `status` of `rtc@6100`. The config survives `olddefconfig`, `drivers/rtc/` compiles.

**Not tested on hardware.** No full build, boot or power-off test yet. Steps and stop condition are in `docs/handoffs/oneli-rtc.md`.

**For Astra:** AGENTS.md allows no shared DTS changes in this round. The owner asked for this one, so it stays an optional patch.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
