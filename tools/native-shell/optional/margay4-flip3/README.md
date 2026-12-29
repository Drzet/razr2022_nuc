# One RAM session, use then charge · #58

Order of the owner, 29 December: Android's limits, charge in two stages, no separate second trial. Written by `flip`, reworked by the coordinator while `flip` was offline, then corrected after an independent review. Source only. The [first session](../margay4-flip/README.md) has to be finished with its own `back`. The separate flip2 session is skipped.

## The session

1. cat5 checks the installed margay4, restarts it once, starts the RAM kernel once and hands over. It refuses before any change if the flip pack is not at least 30 mV higher than the main pack.
2. On the phone, all cables out, one `y`: resistor path for 30 s, off, readback. Then resistor for 10 s and the direct path up to the end of 210 s, off, readback.
3. Wall charger in, second `y`: ten minutes of charge. 300 mA for three minutes, then 60 mA more every ten seconds while the gap is at most 60 mV and the pack at most 4400 mV. Never above the policy, at most 1200 mA.
4. Every step ends with CE_N high, both switches low, charge and boost off, zero current. The last lines say what each path gave and why something stopped.

Use comes first because the main pack is the higher one after a fast charge. If the packs get level, the use ends in good order (`evened-out`) and the charge can still run.

## Limits

| | Android | here |
|---|---|---|
| Both paths | corrected gap 0 to 400 mV | 20 to 400 mV, resistor first for 10 s |
| Resistor only | above 400 to 800 mV | same |
| Once connected | gap, checked again and again | measured current. Off at 1200 mA discharge, or after 3 readings above +10 mA |
| Charge by gap | 1200, 900, 600, 300, 0 mA at 60, 90, 120, 150 mV | same table. Beyond 150 mV a pause of at least 30 s |
| Discharge protection | 1500 mA | 1200 mA |

* **Why current and not the gap once connected.** Both terminals are then tied by some 25 mΩ. Their difference is within reading error.
* **Resistance of the flip pack.** The first charge raised it by 181 mV within ten seconds at 291 mA and it fell by 152 mV within four seconds after the stop. That is 0.5 to 0.6 Ω after seconds, more than the 40 mΩ of the correction, Android's fallback. The value in the first moment is not known. With 0.15 Ω instead, 400 mV would drive about 1.5 A until the 1200 mA limit opens the path one or two seconds later. U900 limits to 2.13 A nominal. With the 86 mV of 29 December less than 0.6 A is expected.
* **The first charge.** The cause of its end is not known. A gap above 150 mV fits, with the main pack at 4231 mV or less at that moment, but that voltage was not recorded. A stale watchcat, one negative main reading, too little USB reserve or a flip current out of range gave the same code. All of these are now told apart in the log. A gap is a pause, a short deficit has 30 s.
* Main pack up to 4450 mV is accepted as a reading. Motorola charges it to 4400 mV. This driver does not charge it.
* The heat steps of 900, 600 and 300 mA at 36, 39 and 42 °C are our own. Android's values were not found. They matter only above 600 mA.

## If something freezes

[Board evidence](../../../../docs/evidence/flip-battery-58.md). U900 blocks reverse current and limits forward current. The resistor branch conducts both ways through at least 1 to 4 Ω, so some hundred mA at most. Both packs stay within their charge voltages. `[INFERRED]` A freeze with closed paths is therefore bounded by hardware while no charge runs. A freeze during the charge leaves it running, now with up to 1200 mA instead of 300, without anyone watching the temperature. After ten seconds without feeding, watchcat asks for a reset. That the charger stops in this reset is not shown, the startup stop acts only in Debian. The pack's own protection is the last barrier, as decided by the owner. After a reset during the charge restart once more normally before `back`.

## Offline checks

`./check-recipe source`, `./test-policy`, `python3 -B test.py`, `./test-session`. `./test-policy OUTPUT` also compiles the three ARM64 objects. `sim.c` runs the real polling, steps, stops and register writes against a model of both packs and asserts at every moment that charging and connecting exclude each other. The gauge in it lags by up to two seconds. No bus delays, no charger faults at plug-in, one resistance per pack. The model is not a measurement.

`unattended.h` and `normal.c` are an offline model for a later normal kernel. Not part of this kernel.

## Commands

After review and release only. cat5: `./run-margay4-flip3 build`, then `go`. Phone, all cables out: `sudo /usr/bin/python3 -IuB /run/flip58/charge.py`. A refusal before the first `y` can be repeated. Ctrl+C stops. On any error unplug power, keep the output. Later restart normally with the cat5 cable in and use `./run-margay4-flip3 back`.
