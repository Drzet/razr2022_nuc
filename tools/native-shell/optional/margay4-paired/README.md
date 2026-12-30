# Automatic flip charging and use on margay4

Offline candidate for [#58](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8226143371), based on [flip3](../margay4-flip3/README.md). No release or installation. The normal kernel uses one driver for both paths. No prompt, timed trial, supervisor or userspace heartbeat.

## What changed after the session

* The main pack reached 4453 mV at +2052 mA. The old 4450 mV check stopped a working charge. Use 3000–4600 mV as a data check only. The upper bound gives 147 mV above the observation and reuses the numerical boundary of the flip overvoltage check. It establishes neither a main pack rating nor a charging target. Main charging stays under its own controller.
* USB current_now reported 397 mA during that reading. The driver never requests it. Take half the lower of USB CURRENT_MAX and INPUT_CURRENT_LIMIT, round down to 100 mA and cap at 1200 mA. Require at least 400 mA advertised. Program and verify the flip charger's input limit separately from battery current. This allocation leaves half for other loads but cannot measure spare power. No start while main current is negative. A running deficit immediately cuts input to 200 mA and charge to at most 180 mA. The input grant cannot grow in that run. After 30 continuous seconds stop for 180 s. The fourth such stop waits for unplug.
* The flip reached 480 mA. At a corrected gap of 127 mV the grant fell to 300 mA and the gauge still reported 474 mA one second later. Allow three seconds for a downward step, always subject to the 1214 mA ceiling. Higher rates remain untested on this phone.
* Both packs supplied the phone for three minutes with the corrected gap crossing zero (−43 to +21 mV). Use the gap for entry and measured current for reversal. Ten-second logs cannot rule out a connection transient.

## Operation

Require agreement on cable presence and 15 s of eligibility in isolation. Only a wall charge starts watchcat and requires another sample after CPU hotplug. A source change stops the previous path first.

On battery, measured and corrected flip minus main must both be 20–800 mV. Start through the resistor. After at least 10 s allow direct connection with measured difference 0–400 mV and corrected gap at most 400 mV. Stop at −1200 mA or +300 mA. Three successive readings above +10 mA mean the packs have evened out. Disconnect for 60 s, then require another 15 s of qualification.

On wall power, start at up to 300 mA for three minutes. Increase by at most 60 mA every ten seconds where the thermal, voltage and input limits allow. Above 150 mV corrected gap pause for at least 30 s and require at most 120 mV for fresh qualification. Restart at stage one. No observed charge by the end of stage one stops the run and requires fresh qualification. Charger completion, gauge full, 100% or 4480 mV holds charging off. Recharge needs below 4280 mV with all full indications cleared.

Both packs must be at least 3000 mV and 0 to below 45 °C. A low flip flag blocks use. No forced connection to rescue a low main pack. A missing gauge, invalid reading or empty flip pack inhibits both paths. Transient read failures retry after a delay. There is no deep-discharge recovery mode. Protection trips, unexpected charging and actuator failures can latch off. An unconfirmed stop is retried while running.

## Polling and retry

[Android uses 100 s on battery and 10 s when charging](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8127082603). Here a stable direct path or disabled pack on battery gets a 10 s interval after 10 s of stability. This bounds the wait for the first sign of reversal. A short peak between samples can be missed. Keep 1 s while charging, qualifying, on the resistor, after an event, on positive flip current, at a flip current change above 50 mA or either temperature at 39 °C or higher. Cable interrupts still check the path immediately. Expire the sample two seconds after the next poll is due (3 or 12 s). The read and apply deadline stays one second.

A use-current stop, delayed poll, lost permission or missing charge opens the paths and delays the next sample by 1, 2, 4, 8, 16 then 30 s. Eligibility starts over. Five minutes of good samples clears the retry count. A failed inhibit, write or readback, unexpected charge or protection trip still latches. The separate USB deficit and evened-out waits remain.

## Freeze and power transitions

Reserve CPU1 for the private ten-second watchcat only when preparing or running a wall charge. Release it after verified isolation. Never load the standalone core watchdog alongside this driver. Successful polling, application and readback replace the userspace lease. Separate expiry work still depends on Linux running.

[INFERRED] Without watchcat a Linux freeze can leave the last charge settings in force without pack temperature or budget updates. On battery a frozen Linux can leave the switches connected. The [review](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8226736713) relies on U900 blocking reverse current and limiting forward current, the series resistance of the other path and both packs’ own protection. A reverse current can still flow through the resistor. The charger timers cannot disconnect those paths. The [board evidence](../../../../docs/evidence/flip-battery-58.md) shows a fixed TS divider. External pulls cannot override actively driven pins.

The SGM register watchdog stays disabled. Reverting to defaults with CE_N low risks enabling charge at 2040 mA and 4208 mV. The enabled safety timer retains CHG_TIMER selection. The [SGM41516 data sheet, p. 27](https://www.sg-micro.com/rect/assets/3d8571cb-6d41-4154-8ee5-929f5b2630d5/SGM41516_SGM41516D.pdf#page=27) specifies two hours below VBATLOW and seven or sixteen hours above it. Regulation can halve the timer clock with TMR2X and faults can pause it. This cannot replace timely cut-off. Watchcat requests reset, with no proof that a common failure or reset with active pins always isolates both paths. Pack protection is the last barrier. Android-equivalent safety remains unverified.

Suspend preparation inhibits before freezing tasks and vetoes a failed stop. Resume requalifies. Shutdown and removal close permission and attempt isolation. Driver binding starts inhibited. Charging-only mode must leave the Debian enable service inactive. There is no new protection before driver binding or in firmware.

## Switch and display contract for review

The proposed Debian integration uses the existing oneli-flip-watch.service with paired-reader.conf in its drop-in directory. Only the paired kernel loads oneli_flip and uses /usr/local/lib/oneli-packs/paired-reader generated by reader-check in a private temporary directory. Other kernels retain the installed reader. The paired reader uses the driver instead of opening a second I2C path. It preserves temperature and unexpected-charge alarms. The separate oneli-paired.service checks the reader and enables automatic operation once on normal Debian startup. It stops if the monitor service disappears.

After reviewed installation, `sudo systemctl disable --now oneli-paired.service` requests isolation and prevents automatic enable on later boots. Monitoring remains available. Check `/sys/class/power_supply/oneli-flip/state` for disabled. Treat off-unconfirmed as unknown hardware state. The enabled attribute is permission for this boot. State includes phase, permission, commanded charge and input limits in mA, watchcat, interval_ms and the last stop reason. Use standard status and current_now for actual direction and current. A charge grant alone does not prove current flow.

## Owner route after coordinator release

Run from this directory on cat5, with the phone unfolded. Use the same checkout and retained build throughout. No step is released in this PR. The coordinator records the full digest from `./check-recipe source` as the first line of `released-build`, then `ram DIGEST` in `released-starts`, then `recipe DIGEST` in `released-boot_a` after reviewing the result.

1. `./run build` checks margay4 and makes a separate build. It checks the 119 patches, resulting driver files, kernel, device tree, module set and reader. No phone.
2. Save work and connect directly to cat5. `./run ram` requires the flip voltage 30–400 mV higher for this comparison. It stages the modules, inactive switch service, reader and fallback stop for margay4. Follow the fastboot prompt once. Only RAM is started. The attempt is spent even if that start fails.
3. Disconnect cat5 and run the single command printed for the phone. Turn the screen off for nine minutes. The check keeps Linux awake. It takes two three-minute windows, disabled first, then with both packs delivering. It checks both panels via DRM and samples cached signed currents every five seconds. A repeated value can be the same cached sample. The sum estimates total drain in mA, not energy or a controlled power benchmark. Wake the screen and connect the wall charger when prompted. The check verifies the off switch, automatic connection, automatic charge with watchcat, then isolation and charger readback. On failure unplug and use back.
4. Reconnect cat5. `./run result` collects the readings in ~/oneli/private/margay4-paired and verifies the same boot, image and installed fallback. Leave the RAM kernel up for review with the switch off.
5. After the installation release, `./run install` rechecks that result, enables the service for normal startup and writes only boot_a. Follow the fastboot prompt. It verifies the new boot, partition, modules and live services. `./run finish` repeats just those checks.
6. `./run back` uses the retained margay4 and removes the paired services and module set. From RAM it restarts normally without flashing. If installation changed boot_a, it restores the verified margay4 image there. If a RAM start failed, start normally first. After a failed installation, back also handles a phone already in fastboot.

## Verification

Run `./check` here. It checks the merged driver inputs and private watchdog source, compiles the policy and actual polling code with simulated hardware, and checks reader alarms and unit syntax where systemd-analyze is available. The four-hour model includes eight plug cycles. Separate cases cover 20 gauge phases, the observed voltage and current tail, deficit, full and recharge, reversal and rest, expiry, missing gauge, empty pack, suspend, shutdown and disable. The model also covers repeated 3 A loads with reduced simulated resistance, a frozen poll, 1.5 s delays, expired permission and a bad readback. The phone script is checked against a simulated clock, including screen wake and loss of readings. Simulation cannot verify physical switching, reset, thermal behaviour or service startup on the phone.

With an ARM64 compiler and CROSS_COMPILE set, `./check "$PREPARED_ARM64_OUTPUT"` also compiles only oneli_flip.o with warnings as errors. No kernel link. Omit the optional recipe and units to retain the installed margay4 setup.
