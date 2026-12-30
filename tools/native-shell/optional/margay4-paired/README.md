# Automatic flip charging and use on margay4

Offline candidate for [#58](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8226143371), based on [flip3](../margay4-flip3/README.md). No release or installation. The normal kernel uses one driver for both paths. No prompt, timed trial, supervisor or userspace heartbeat.

## What changed after the session

* The main pack reached 4453 mV at +2052 mA. The old 4450 mV check stopped a working charge. Use 3000–4600 mV as a data check only. The upper bound gives 147 mV above the observation and reuses the numerical boundary of the flip overvoltage check. It establishes neither a main pack rating nor a charging target. Main charging stays under its own controller.
* USB current_now reported 397 mA during that reading. The driver never requests it. Take half the lower of USB CURRENT_MAX and INPUT_CURRENT_LIMIT, round down to 100 mA and cap at 1200 mA. Require at least 400 mA advertised. Program and verify the flip charger's input limit separately from battery current. This allocation leaves half for other loads but cannot measure spare power. No start while main current is negative. A running deficit immediately cuts input to 200 mA and charge to at most 180 mA. The input grant cannot grow in that run. After 30 continuous seconds stop for 180 s. The fourth such stop waits for unplug.
* The flip reached 480 mA. At a corrected gap of 127 mV the grant fell to 300 mA and the gauge still reported 474 mA one second later. Allow three seconds for a downward step, always subject to the 1214 mA ceiling. Higher rates remain untested on this phone.
* Both packs supplied the phone for three minutes with the corrected gap crossing zero (−43 to +21 mV). Use the gap for entry and measured current for reversal. Ten-second logs cannot rule out a connection transient.

## Operation

Require agreement on cable presence and 15 s of eligibility in isolation. Start watchcat and sample again before connecting. A source change stops the previous path first.

On battery, measured and corrected flip minus main must both be 20–800 mV. Start through the resistor. After at least 10 s allow direct connection with measured difference 0–400 mV and corrected gap at most 400 mV. Stop at −1200 mA or +300 mA. Three successive readings above +10 mA mean the packs have evened out. Disconnect for 60 s, then require another 15 s of qualification.

On wall power, start at up to 300 mA for three minutes. Increase by at most 60 mA every ten seconds where the thermal, voltage and input limits allow. Above 150 mV corrected gap pause for at least 30 s and require at most 120 mV for fresh qualification. Restart at stage one. No observed charge by the end of stage one latches off. Charger completion, gauge full, 100% or 4480 mV holds charging off. Recharge needs below 4280 mV with all full indications cleared.

Both packs must be at least 3000 mV and 0 to below 45 °C. A low flip flag blocks use. No forced connection to rescue a low main pack. A missing gauge, invalid reading or empty flip pack inhibits both paths. Transient read failures retry after a delay. There is no deep-discharge recovery mode. Protection trips, unexpected charging and actuator failures can latch off. An unconfirmed stop is retried while running.

## Freeze and power transitions

Keep CPU1 for the private ten-second watchcat while the outputs can be active. Release it after verified isolation. Never load the standalone core watchdog alongside this driver. Successful polling, application and readback replace the userspace lease. Separate three-second expiry work still depends on Linux running.

[INFERRED] Without watchcat a Linux freeze can leave the last charge settings in force without pack temperature or budget updates. On battery the switches may stay connected, including reverse flow through the resistor. The charger timers cannot disconnect those paths. The [board evidence](../../../../docs/evidence/flip-battery-58.md) shows a fixed TS divider. External pulls cannot override actively driven pins.

The SGM register watchdog stays disabled. Reverting to defaults with CE_N low risks enabling charge at 2040 mA and 4208 mV. The enabled safety timer retains CHG_TIMER selection. The [SGM41516 data sheet, p. 27](https://www.sg-micro.com/rect/assets/3d8571cb-6d41-4154-8ee5-929f5b2630d5/SGM41516_SGM41516D.pdf#page=27) specifies two hours below VBATLOW and seven or sixteen hours above it. Regulation can halve the timer clock with TMR2X and faults can pause it. This cannot replace timely cut-off. Watchcat requests reset, with no proof that a common failure or reset with active pins always isolates both paths. Pack protection is the last barrier. Android-equivalent safety remains unverified.

Suspend preparation inhibits before freezing tasks and vetoes a failed stop. Resume requalifies. Shutdown and removal close permission and attempt isolation. Driver binding starts inhibited. Charging-only mode must leave the Debian enable service inactive. There is no new protection before driver binding or in firmware.

## Switch and display contract for review

The proposed Debian integration uses the existing oneli-flip-watch.service with paired-reader.conf in its drop-in directory. Only the paired kernel loads oneli_flip and uses /usr/local/lib/oneli-packs/paired-reader generated by reader-check in a private temporary directory. Other kernels retain the installed reader. The paired reader uses the driver instead of opening a second I2C path. It preserves temperature and unexpected-charge alarms. The separate oneli-paired.service checks the reader and enables automatic operation once on normal Debian startup. It stops if the monitor service disappears.

After reviewed installation, `sudo systemctl disable --now oneli-paired.service` requests isolation and prevents automatic enable on later boots. Monitoring remains available. Check `/sys/class/power_supply/oneli-flip/state` for disabled. Treat off-unconfirmed as unknown hardware state. The enabled attribute is permission for this boot. State includes phase, permission, commanded charge and input limits in mA, watchcat and the last stop reason. Use standard status and current_now for actual direction and current. A charge grant alone does not prove current flow.

## Verification

Run `./check` here. It checks the merged driver inputs and private watchdog source, compiles the policy and actual polling code with simulated hardware, and checks reader alarms and unit syntax where systemd-analyze is available. The four-hour model includes eight plug cycles. Separate cases cover 20 gauge phases, the observed voltage and current tail, deficit, full and recharge, reversal and rest, expiry, missing gauge, empty pack, suspend, shutdown and disable. Simulation cannot verify physical switching, reset, thermal behaviour or service startup on the phone.

With an ARM64 compiler and CROSS_COMPILE set, `./check "$PREPARED_ARM64_OUTPUT"` also compiles only oneli_flip.o with warnings as errors. No kernel link. Omit the optional recipe and units to retain the installed margay4 setup.
