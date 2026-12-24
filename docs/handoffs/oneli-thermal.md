# Thermal (T) · 22 December 2026 · the case had no sensor, Motorola's own limits found

1. **Native Linux has no temperature reading for the case or the board.** The ADC driver finds no channels in our device tree and stops. The five power-chip "temperatures" show 37.0 °C at all times below 95 °C: a placeholder, not a measurement.
2. **Motorola slows this phone down from 40 °C estimated surface temperature.** Native Linux only acts on the chip, at about 95 °C. That is why the 21 December stress test got so hot without any warning.
3. **Keep the rule: no sustained load yet.** The monitor works on the current image. The surface estimate needs the optional build (section 5).

- Branch `claude/thermal` from `dbb9b9d`. Default build, shared scripts and the PID 1 correction are untouched. No handset was used.
- Paths: `tools/native-shell/optional/thermal/`, two workflows, this file.
- Tested: `58e4bb2f`, [run 51149591364](https://github.com/Drzet/razr2022_nuc/actions/runs/51149591364), passed. DTB SHA-256 `46e56a76…`. Kernel 6ae44419 with the 18 default patches. Stock arm64 `defconfig` in CI, changed objects and DTB only. **The full lab build has not been run.**
- **Stop condition.** Offline work ends here. Next is the owner's read-only run 1.

## 1. What is delivered

| Item | Purpose | Check |
|---|---|---|
| `oneli-thermal` | Read-only report: 32 chip sensors, board, battery, requested and real CPU and GPU clocks. Each value has a state | 26 host tests, system calls traced: nothing opened for writing |
| `patches/0001` | Optional. Describes 8 board thermistors and 3 power-chip sensors. No trips, so a bad reading cannot shut the phone down | Only 11 channels added to the DTB, schema clean |
| `patches/0002` | Optional. Fixes a driver fault: after a missed interrupt the ADC driver returns **the previous sensor's value as if it were new**. Mainline 7.4 has it too | Real driver code in KUnit: unpatched returns the other sensor, patched returns an error |
| `oneli-skin-limit` | **Proposal only.** Motorola's clock limits by surface estimate. Shows, does not act, unless given `--apply` | Host tests. Not installed by anything |
| `stock-policy.json` | Motorola's thresholds as facts, no stock file | Read from the pinned Android 14 package in CI |
| `options.sh` | Selects 0001 and 0002. `TRACE=1` adds the event tracer, which the default build lacks | Applies alone and with the pack, fingerprint and camera patches |

**States:** `missing` (not in this kernel), `error` (read failed), `suspect` (open or shorted sensor, or a conversion that timed out), `stale` (unchanged for 2 minutes while the chip temperature moved), `placeholder` (the 37 °C case). None of them is used in an estimate or shown as zero.

**Side effects:** each board reading runs one ADC conversion, each battery reading (at most every 10 s) sends one request to the ADSP. The hardware CPU clock is only read under `schedutil`. Under other governors that read can make the kernel re-apply its clock setting.

## 2. Sensor map

| Sensor | Hardware | Motorola name | Native today |
|---|---|---|---|
| 32 chip zones | TSENS 0 and 1, channels 0–15 | `cpu-1-0` = our `cpu4-top` and so on, full list in the monitor | works, 0.1 °C steps |
| `msm_therm` | PM8350 THM1 | `msm-therm`, near the SoC | 0001 |
| `schg_therm`, `chg_therm` | PM8350 THM2, THM3 | charger area | 0001 |
| `wifi_therm` | PM8350 THM4 | `wifi-therm` | 0001 |
| `cam_therm` | PM8350 THM5 | `cam-therm` | 0001 |
| `quiet_therm` | PM8350B GPIO2 | `quiet-therm`, away from heat sources **[INFERRED from the name]** | 0001 |
| `xo_therm` | PMK8350 THM1 | crystal | 0001 |
| `conn_therm` | PM8350B THM4 | shared Cape entry, **not confirmed as fitted** | 0001 |
| `pa-therm0`, `pa-therm1` | modem firmware | radio amplifiers | **not reachable** without the modem |
| 5 power chips | alarm at 95 °C, shutdown at 115 °C | same | alarm only |
| Main battery | ADSP, 0.1 °C | same | works, wrong below 0 °C (corrected in the monitor) |
| Flip battery | BQ27426 | `flip_battery` | none, see [package P](https://github.com/Drzet/razr2022_nuc/blob/claude/pack-telemetry/docs/handoffs/oneli-pack-telemetry.md) |

**Units.** The board sensors are 100 kΩ thermistors with a 100 kΩ pull-up: R = 100 kΩ × code / (16384 − code), then the kernel's table. Code 8192 is 100 kΩ, 25.6 °C. The test runs the kernel's own functions. Motorola's kernel has the identical 168-point table and channel numbers.

## 3. Motorola's policy

For these board sensors the device tree holds only dummy 125 °C values. The real policy is in `thermal-engine-oneli.conf`, SHA-256 `6b4f36e9…`, from Android 14 U2SLS34.1-42-14-11 ([run 51146110470](https://github.com/Drzet/razr2022_nuc/actions/runs/51146110470)).

**Surface estimate ("fuse")** = 19 % msm + 24 % schg + 18 % chg + 14 % wifi + 13 % + 13 % for the two radio sensors. Limits step in as it rises:

| Estimate | CPU 0–3 | CPU 4–6 | CPU 7 | GPU |
|---|---|---|---|---|
| 40 °C | | 1651 MHz | 1402 MHz | |
| 41 °C | | | | 580 MHz |
| 42 °C | 1440 MHz | 1440 MHz | 1286 MHz | |
| 43 °C | | | | 439 MHz |
| 44 °C | | | | 364 MHz |
| 45 °C | | 1210 MHz | **off** | |
| 46 °C | | | | 324 MHz |

- This is the default profile. The game and benchmark profiles wait until 46–50 °C. **No clock profile goes above 50 °C.**
- Charging is reduced from 36 °C.
- Motorola also ties board readings to warning levels of 40 to 50 °C. `quiet_therm` at 42.8 °C belongs to level 40, 54 °C to level 50. I read these levels as skin temperature **[INFERRED]**.

**Without the modem 26 % of the formula is missing.** The monitor computes two values: the missing part follows the other sensors, or equals the hottest one. It uses the higher. How far that is from the real case temperature is unknown until it is measured.

## 4. Clocks and the 21 December test

| Reading | Meaning |
|---|---|
| `scaling_cur_freq` | What Linux **asked for**. It stayed at maximum in the test and says nothing about throttling |
| `cpuinfo_cur_freq` ("hardware") | Clock reported by the CPU clock hardware, root only |
| `cpuinfo_avg_freq` ("measured") | Cycle counters over about 20 ms. Best source, if this firmware allows it. Run 1 shows that |
| GPU `cur_freq` | Request only. The monitor derives the real clock from each program's GPU cycles and busy time |

**The interrupt counts (2461 and 1637) are episodes, not time.** The driver turns the interrupt off when it fires, then checks every 10 ms until the limit is gone. The counts prove that hardware throttling happened. They cannot say for how long or how much. The monitor compares request and hardware clock directly.

**Trace.** `oneli-thermal trace FILE` gives the time below the requested clock, the clock lost and the lowest limit per cluster. `hw_pressure` alone overstates throttling: the driver leaves the last value standing after the limit has gone. Only a limit below the request counts.

**Proposal against the older to-do.** `native-status.md` suggests CPU cooling at 75/85 °C chip temperature. I advise against it. It would slow short bursts while the case is still cool, and it does not know the case temperature. Upstream dropped such CPU trips for the newer SM8650 because the hardware does this better ([discussion](https://lkml.rescloud.iu.edu/2501.1/03912.html)). The missing part is the surface limit, which is what `oneli-skin-limit` adds. It only lowers maximum clocks, turns no core off and restores the old limits when stopped.

## 5. Owner runs

**Run 1 · current image, idle desktop, phone on cat5 USB.** Nothing is installed. Do not move the cable while it runs. The connection closes by itself.

```
sudo ip link set usb0 up; sudo ip addr replace 172.16.42.2/24 dev usb0; cd ~/oneli/razr2022_nuc && git fetch -q origin && git show origin/claude/thermal:tools/native-shell/optional/thermal/oneli-thermal | ssh root@172.16.42.1 python3 - ; ssh root@172.16.42.1 "dmesg | grep -i adc5"
```

Send the whole output.

| Look at | Expected | Otherwise |
|---|---|---|
| Chip | values, 32 sensors valid | the warning names the missing ones |
| Power chips | all `placeholder` | a real alarm step: stop, let it cool |
| CPU "measured" | a clock or `idle` | "not in this kernel": firmware blocks the counters, "hardware" remains |
| Last line | `no channels defined` | empty: the module was not loaded or the log has rolled over |

**Run 2 · optional build, own session, needs Astra's release.**

```
cd ~/oneli/razr2022_nuc && git fetch -q origin && git worktree add --detach ~/oneli/therm-build origin/claude/thermal && cd ~/oneli/therm-build && ( . tools/native-shell/optional/thermal/options.sh && bash tools/native-shell/build-combined.sh )
```

Pin the exact commit in the runbook first. After boot, use the command of run 1.

1. **Cold and idle:** all board sensors should be within a few degrees of each other and of the room. One that is far off is not fitted or wrongly mapped. Leave it out.
2. **Calibration:** normal desktop use, no stress test. Measure the outside of both halves with a thermometer, once cool and once warm, next to the monitor's estimate. That is the missing evidence.
3. Only then a longer load, with `--watch 5` running. **Stop at 45 °C estimate, 45 °C main battery, or any suspect or stale board sensor.** 45 °C is my choice, from Motorola's step where CPU 7 goes off **[INFERRED]**. The flip battery needs P's build or a hand on that half.

**Rollback:** flash 69a1eefa and push its own modules. The monitor leaves nothing on the phone.

<details><summary>Trace recording, only with a TRACE=1 build</summary>

Start it before the load, as root on the phone:

```
T=/sys/kernel/tracing; mkdir $T/instances/oneli; cd $T/instances/oneli && echo 8192 > buffer_size_kb && for e in hw_pressure/hw_pressure_update power/cpu_frequency thermal/thermal_temperature; do echo 1 > events/$e/enable; done; sleep 60; echo 0 > tracing_on; cat trace > /root/oneli-trace.txt; cd / && rmdir $T/instances/oneli
```

</details>

## 6. For the other packages

- **Iris:** the short decode and reopen test does not need this build. Longer playback waits for run 2, step 3.
- **G:** GPU trips are 85 °C here and 95 °C at Motorola. I changed nothing. `cur_freq` is a request, use the monitor's measured clock for benchmarks. A GPU below 900 MHz may simply be hot.
- **P:** `schg_therm` and `chg_therm` are board sensors near the charger, not pack temperatures. Charger ADC channels are left to P. Our patches apply together in either order.
- **S:** the patches add no wake source and no periodic measurement.

## 7. Open

1. Real case temperature against the estimate. No measurement exists.
2. Whether every board sensor is fitted, above all `conn_therm`.
3. Whether the ADC is accessible to Linux on this phone. If the firmware owns it, reads should fail with an error **[INFERRED from the bus driver]**. This path does not touch the secured pins that caused the December resets.
4. How thermal-engine rounds and applies its −0.6 °C correction. It changes the result by 0.6 °C at most.
5. Kernel config: the producer's `kernel.config` was not available here. I used `defconfig` plus our desktop and trim fragments locally.

**Sources and licences.** Motorola [device tree](https://github.com/MotorolaMobilityLLC/kernel-devicetree/blob/90fa7be1db5bd47202673d4431408659149a7359/qcom/cape-oneli-thermal-overlay.dtsi), unchanged for the board sensors in the T3SL33.16-22-10 release, and [surface-temperature driver](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/blob/e9dd9c32c69ef3337845e405309b81da678096d8/drivers/misc/mmi_sys_temp/mmi_sys_temp.c), GPL-2.0, read only: it just stores what the thermal service computes. Patch form follows `sm8450-hdk.dts` and `sm7325-motorola-dubai-common.dtsi` in our tree. Mainline 7.4 has no board sensors for oneli and no CPU cooling maps for SM8450. An [upstream patch for those maps](https://www.spinics.net/lists/devicetree/msg490106.html) from 2022 is not in the tree.
