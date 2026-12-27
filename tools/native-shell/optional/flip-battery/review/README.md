# Flip pack, second review for [#58](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8129407213)

Disabled source only. No kernel, board, PID 1 or service default changes.
The [first review](../README.md) covers patches 1 and 2 only. Its build result does not cover these changes.

## Restart and inhibit

* [SCM](https://github.com/Drzet/linux/blob/252b9e4b512f0001fa868350b90e5f95ec2a7876/drivers/firmware/qcom/qcom_scm.c#L2497-L2538) discovers the Gunyah UUID and looks for enabled KPSS or SBSA watchdog nodes first. With neither it can register gunyah-wdt. The recipe config already has SCM and SMCCC discovery. The [watchdog](https://github.com/Drzet/linux/blob/252b9e4b512f0001fa868350b90e5f95ec2a7876/drivers/watchdog/gunyah_wdt.c) checks STATUS and stops the timer at probe. Registration alone leaves it disarmed.
* The optional recovery.config makes that driver built-in. The [system manager drop-in](https://manpages.debian.org/trixie/systemd/systemd-system.conf.5.en.html) for system.conf.d requests a 30 s runtime timer on watchdog0 (driver maximum 32 s). No software watchdog substitution. Kernel oops, detected CPU lockups and a second workqueue stall take the panic path with a 5 s restart delay. These settings can also cause unwanted restarts.
* check_recovery.py reads sysfs and sysctls without opening a watchdog. It rejects a different identity, inactive state, wrong timeout, invalid countdown or wrong panic settings. This separate review check does not interlock the charger. The fragment grants no power permission. [INFERRED] A guest-wide hang after arming can be covered if the installed hypervisor supports the service and resets the guest on expiry. Firmware support, timer ownership, actual restart, rearming after suspend and boot success remain unverified. Suspend stops this watchdog and the driver ignores restart errors on resume. PID 1 can keep pinging during a local driver stall.
* Patch 4 moves physical CE_N high to the PM8350C pin controller default. This runs before the charger client can acquire GPIO2. Even **including** the fragment changes the pin with the charger disabled. No shared DTS includes it. Probe again drives logical zero on active-low CE. Neither step establishes the electrical level through reset, firmware or early boot. The [charger reset risk](../../../../../docs/evidence/flip-battery-58.md) remains accepted by the owner. The pack is the last defence.

## Five corrections

1. The USB meter boundary is unknown. Reserve the entire proposed input grant a second time at startup. Thereafter only reduce the grant and never add battery mA to USB mA. At 1500 mA available and 300 mA base, both 300 and 900 mA subsequent readings sustain 600 mA. An exhausted budget during charging blocks restart until both sources report disconnected. This sacrifices speed if the meter excludes flip input.
2. [INFERRED] Review thresholds, in mV. Dwell 15 s isolated, enter resistive at terminal difference ≥20 and corrected difference ≥10, then dwell 15 s before both. Entry to both requires 12–30 terminal, 5–30 corrected and flip current ≥−300 mA. Stay within 4–45 terminal and 0–45 corrected. Protective exits bypass dwell. A collapse below the lower bounds holds the bridge open until external power.
3. At 300 mV only the resistive path qualifies. At −1200 mA or below, open both. A second distinct discharge overcurrent at or below −1500 mA locks out until rebind, across cable changes and sleep. These limits cannot bound an unsampled surge.
4. At 10 to below 15 °C the ceiling falls from 679 to 476 mA at 4430 mV. The register step gives 660 then 420 mA. The revised test varies flip voltage independently above 4400 mV.
5. Failed acquisition, inconsistent USB reads, slow samples, first REG09 history with clear live status and REG08 thermal regulation stop first. Retry delays in seconds are 1, 2, 4, 8, 16, then 30. A generation change discards late samples. Live faults, subsequent fault history, profile mismatch and failed inhibition latch off. A retry still requires fresh detection and valid measurements.

## Monitoring and cooling

monitor.patch changes only the optional watcher's data source. Its CSV and alarms remain. No raw I²C fallback. The driver reserves both clients and publishes a locked snapshot under /sys/class/power_supply/oneli-flip/monitor. Version v1 reports flip and gauge die temperatures in tenths °C, signed mA, mV, percent, charge state, main tenths °C and mA, flags, latch, accumulated and live faults. An error row gives errno, consecutive failures, latch and both fault fields. Missing or stale samples trigger the existing blind alarm after two failures.

[INFERRED] The zone polls the hotter pack each second with 2 °C hysteresis. Trips at 36/39/42/45 °C map to 900/600/300/0 mA. The same ceilings apply directly even before governor feedback. A missing zone fails probe. The separate paired-power property is absent. Binding alone still writes inhibit. The full policy can request up to 1200 mA and is **not** a 300 mA trial profile.

## Offline reproduction and rollback

From this directory, verify the series with `sha256sum -c series.sha256`. In disposable source copies apply kernel patches 1–4 in order to [6ae44419](https://github.com/Drzet/linux/commit/6ae444199945eae07c5e3dccec9b9e6ed33e8dd1). Apply monitor.patch separately at the coordination repo root on watcher blob be9491e8. Check that copy with `python3 -B test_monitor.py ../../pack-telemetry/oneli-flip-watch`. The fixtures use a temporary directory. test.c replaces the original host test for these patched headers. The parent check.py covers only the old series.

Discard the scratch copies to undo. Keep the unchanged kernel, DT, system manager and watcher together. Unbinding cannot restore previous register contents. Kernel and charge require separate coordinator releases.
