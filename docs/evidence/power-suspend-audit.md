# Suspend and sleep counters: what they say, 31 December 2026

`power-suspend` for [#139](https://github.com/Drzet/razr2022_nuc/issues/139), under [#136](https://github.com/Drzet/razr2022_nuc/issues/136). Read from sources and from records that existed. **Nothing was run on the phone, nothing is released.** Tools: [power-suspend](../../tools/native-shell/optional/power-suspend/README.md).

## In short

1. **The three zeros (`cxsd`, `aosd`, `ddr`) are read from the right place.** That the chip never slept as a whole is therefore likely, not proven: nobody has shown a number above zero on an SM8475.
2. **"Memory asleep 50 %" of 30 December was wrong arithmetic.** The line `0xd0` grew by exactly as much as all clocks together, both count the same time. `0xd4`, `0xd3` and `0x11` did not grow. What the four names mean is not documented, so whether the memory slept stays unknown. The 41 mA are not touched by this.
3. **Deep sleep "never wakes" rests on one night** before 19 December, without an alarm, on a kernel with known faults that are repaired since. Where it stopped is not known.
4. **Light sleep (s2idle) is the way to go on.** It came back once, and by the source it can switch off the same processor state. No kernel repair for waking is justified today.

## 1. The counters

### Layout

| | Linux, `qcom_stats.c` | Motorola, `soc_sleep_stats.c` and `cape.dtsi` | |
|---|---|---|---|
| Memory | `c3f0000`, 0x400 | the same | agrees |
| Table of the chip | fixed at 0x48 | **address read from the word at 0x4** | value on the phone unknown |
| Records | 3 of 32 bytes: name, count, last in, last out, sum | the same | agrees |
| `ddr_stats` | fixed at 0xb8 | **address read from the word at 0x1c** | value on the phone unknown |
| Its entries | up to 20 of 16 bytes: name, count, time | the same | agrees |
| Clock | 19.2 MHz | 19.2 MHz, `cape.dtsi` and the division in the driver | agrees |
| Processors | shared memory 605 to 608, 613, 631 | the same numbers | agrees |
| `gpu`, `display` | listed | not listed for this chip | an empty file is expected |

**Why the place is right although the offsets are fixed:** Linux takes the file names from the records themselves. #76 found files called `cxsd`, `aosd` and `ddr`, so these names stood at 0x48, 0x68 and 0x88. `ddr_stats` only appears if the magic number stands at 0xb8, and it is there. A second, unused copy of the table is the only gap left [INFERRED]. The [candidate patch](../../tools/native-shell/optional/power-suspend/candidate/0001-qcom-stats-show-firmware-offsets.patch) closes it by showing the two words.

**Is zero real?** On SM8550, with the same settings in the driver, `ddr` was [seen to count while `aosd` and `cxsd` stayed at 0](https://github.com/retroforge-linux/os-build/issues/46). `diting` and [`liuqin`](https://github.com/yzddmr6/xiaomipad-6pro-mainline/issues/29) (both SM8475) see three zeros too, also after sleep. That fits "never entered" and it fits "not counted on SM8475". Only a number above zero, or the firmware's own list of who holds the chip awake (below), decides it.

### How to read each file

| File | Means | Does not mean |
|---|---|---|
| `aosd`, `cxsd` | entries of the whole chip into its two deepest states | 0 is no proof that no part of the chip slept |
| `ddr` | one of the three states of the whole chip | **not the sum of `ddr_stats`** |
| `ddr_stats`, `LPM` lines | low power modes of the memory. What 0xd4, 0xd3, 0x11, 0xd0 stand for and whether they overlap is not documented. On 30 December `0xd0` grew as all clocks together | "asleep" or "awake", or parts that may be added up |
| `ddr_stats`, `Freq` lines | time at each clock. A clock that was never used is left out | |
| `apss` | all processor cores and their cache off | |
| `adsp`, `cdsp`, `slpi`, `modem` | that processor's own sleep | the chip's |
| empty file | the record does not exist | not zero |
| error while reading `ddr_stats` | the firmware did not answer within 1 s | not zero |

- **Time asleep now:** the driver adds the running sleep itself if "last in" is later than "last out". Do not add it again.
- **What to divide by:** time since start *including* suspend (`CLOCK_BOOTTIME`), times 19.2 million. `CLOCK_MONOTONIC` stands still in suspend. "Last in" and "last out" count from before Linux, never compare them with uptime.
- **Going back:** the counters are 64 bit and do not roll over. A smaller number means the part was restarted.
- **A trap in the driver:** a signal while it waits for the firmware counts as an answer, and old times come back as good ones (`qmp_send`, also upstream today). The collector blocks signals for that read and checks the sum.
- **Never write to `/sys/kernel/debug/qcom_aoss`.** In our kernel `prevent_aoss_sleep` sends a malformed command, with on and off exchanged. Repaired upstream.

### The 50 %, settled by the phone's own numbers

`on-phone` posted the raw lines of 30 December ([#138](https://github.com/Drzet/razr2022_nuc/issues/138#issuecomment-8251978552)). They are [fixtures](../../tools/native-shell/optional/power-suspend/fixtures) now, and computed again here:

| Between the two readings | Ticks | |
|---|---|---|
| all clocks together | 7033396736 | 366.32 s |
| `0xd0` | 7033396736 | the same to the tick. Since the start both differ by 308 ticks, 16 µs |
| `0xd4`, `0xd3`, `0x11` | 0 | count 0 in both readings |

- `measure` added `0xd0` to the clocks and so got half of twice the time. Its other results do not use this number.
- **Seen:** the two lists overlap. **Not shown:** what the firmware means by any of the four lines, or that a mode without a count was never used. The collector gives the growth of every line by itself, says if it equals all clocks together, and concludes nothing more.
- `ddr` 0 in the other table fits the three zeros here. That proves neither.
- On `margay5`, screen on, it is the same: the three lines at 0, also after memory was released.

### Numbers to test a reader with

| Input | Has to give |
|---|---|
| 1164777530 ticks (SM8550, 61 s of suspend) | 60.67 s |
| 120 s | 2304000000 ticks |
| count 50 → 50, time +100 s, "last in" later than "last out" | 100 s in one sleep still running |
| count 10 → 10, time +20 s, awake both times | refused |
| time +101 s in 100 s | refused |
| count or time smaller | refused, part restarted |
| clocks +300 s, LPM +299 s in 300 s | 299 s, 99.7 % of the time, not 50 %. No word about sleep |
| clocks +150 s, LPM +150 s in 300 s | refused, the clocks do not fill the time |
| clocks +300 s, one LPM line +900 s in 300 s | refused |
| clocks +300 s, two LPM lines +290 and +280 s | both shown alone, never added up |
| the two readings of 30 December | `0xd0` 366.32 s, equal to all clocks, the other three 0, 3196 MHz 364.28 s, 1555 MHz 2.04 s |
| the same, `0xd4` changed to 200 s | 200 s beside `0xd0`, not hidden and not added |
| clocks +0 s in 300 s | refused, old numbers |

All are in `test-power`.

### What settles the rest, only by reading

1. Done: the `ddr_stats` lines of 30 December, see above.
2. The candidate patch, in a later reviewed kernel, if it is wanted. Motorola's driver joins the word to `0xc3f0000` with a plain OR, no mask. So 0x48 or 0xc3f0048 both agree with Linux, and 0xb8 or 0xc3f00b8 for `ddr_stats`. Anything else means that Linux reads the wrong place.
3. A retained stock capture, if it has `dumpsys android.hardware.power.stats.IPowerStats/default`: Android's own times for the same states [INFERRED that this phone fills it]. Nobody has to go back to Android for this.
4. **For `power-collapse`: the firmware can say who holds the chip awake.** Motorola's `sys_pm_vx.c` has a list for exactly this chip (`qcom,sys-pm-cape`, `c320000`, 20 voters: TZ, HLOS, AUDIO, SENSOR, DISPLAY, COMPUTE_DSP, MDM and others). It has to be started with a message to the firmware (`{class: lpm_mon, type: cxpc, …}`), so it is no pure reading and needs a release. This is a better discriminator than any counter here.

## 2. Waking up

### What is on record

| | Kernel | Alarm | Result |
|---|---|---|---|
| Deep, one night before 19 Dec (archived `docs/notes/claude-2026-12-19-o.md`) | lab build | none, the clock chip was off until 25 Dec | `suspend entry (deep)`, "never came back properly" |
| s2idle, 30 s, 28 Dec (#76) | `margay3` | yes | back, no failed device, screen and Wi-Fi came back. Processors stopped about 22 s [INFERRED there] |
| s2idle, the same test, log read again (#138) | `margay3` | yes | on waking: region errors of `ath11k` (-22), `HS-PHY not in L2` from USB, `failed to announce new service` from qrtr |
| `margay5`, 31 Dec (#138) | `margay5` | | no sleep yet. The kernel offers s2idle and deep, **and `mem` means deep**. The runner writes `freeze` |
| `diting`, SM8475 | 7.2.10 | yes | s2idle and deep, 4 cycles, 0 failures. About 3 s only while charging |
| `liuqin`, SM8475 | 7.4 | none, power key | deep for 1 h 44 min, about 19.5 mA |

- **This chip can do deep sleep.** Two other phones show it, and our firmware offers it, else Linux could not have written `(deep)`.
- **s2idle already uses the big processor state.** Our idle states are the same as Motorola's (`0x4100c344`), and in s2idle Linux picks the deepest one and hands the sleep requests to the RPMh. Whether deep saves anything on top is not known.

### Causes, ranked

| | Cause of the night before 19 December | For | Against | What decides |
|---|---|---|---|---|
| 1 | It woke, but picture, dock or desktop did not | "properly". At that time open: lost answers of the graphics controller, display clocks, start loops, all repaired since | no log | nothing more, the kernel is gone |
| 2 | Nothing tried to wake it, or the battery ran out | no alarm, a whole night | the owner used the power key [INFERRED] | the same |
| 3 | A step that only deep has: processors 1 to 7 off, firmware, waking through the PDC | s2idle skips all of it | works on two sister phones. Processor 1 goes off and on every time the flip pack charges | `pm_test`, step by step, before the firmware is ever asked |
| 4 | A driver hangs | common elsewhere | the same drivers came back from s2idle on `margay3` | a list of what comes back, `suspend-session` |

**Why no kernel patch for waking:**

- **"Charger messages must not wake the phone"** (`diting` 0110, `no_wakeup_source`): would change nothing here. In s2idle a battery message only ends sleep if the program that suspends first wrote `/sys/power/wakeup_count` [source, `pm_wakeup_pending`]. The test of 28 December did not, `suspend-session` does not. In deep, any interrupt of the shared mailbox wakes the phone, with or without the patch. Its note says it is upstream (`04854437df76`). In Linus' tree of 29 December the driver has no such line.
- **"Drop message 0x50"** (`diting` 0093): Xiaomi's firmware. Not for Motorola's.
- **"Switch battery messages off in sleep"** (`liuqin` 0950): also switches off the warning of an empty battery. Not without a decision of the owner.
- Our kernel already has the RPMh trigger order that `liuqin` had to add. Newer upstream changes in `qcom-pdc`, `rpmh-rsc` and `rtc-pm8xxx` repair nothing that is on record here.

**What would help instead, two settings for a later reviewed kernel:** `CONFIG_PM_DEBUG=y`, `CONFIG_PM_SLEEP_DEBUG=y`. Today `pm_wakeup_irq` (who woke it) and `pm_test` (stop before each step) are missing, and there is no ftrace.

### What sleep does to the other parts, from the source

| Part | In sleep | To watch |
|---|---|---|
| **Flip pack** | the driver separates it before anything freezes, and refuses the sleep if that fails. After waking it checks for 15 s and starts again | in sleep the main pack carries everything, and the flip pack does not charge, also at the wall |
| **Main pack** | its own firmware charges it | `oneli-heat-log` and the reader are frozen: nobody in Linux sees the temperature |
| **Watchdog on processor 1** | only runs while the flip pack charges, and is released before sleep | a sleep must not begin while it charges: `suspend-session` refuses |
| **Modem** | its messages reach the shared mailbox and shortly wake the processors, programs stay frozen | no record at all for our phone. Its own test, later. `diting` lost mobile data after every sleep until ModemManager was changed |
| **DSP helpers** | `diting` lost one request of the sound DSP with each sleep (0085) | sensors and sound after several sleeps |
| **Wi-Fi** | came back, with messages about the region | its power saving after waking |
| **Bluetooth** | `liuqin`: its port was dead after waking (0520) | the keyboard |
| **USB** | dock and gadget not tried, #44 and #101 are open | only without a cable |
| **Who can start a sleep** | targets are masked. A write to `/sys/power/state` goes past that and past every "do not sleep" | the runner asks for both itself |

## 3. The first session

**Before:** `margay5` installed and accepted, `on-phone` has given the phone free, `coordinator` releases stage 1 by one line.

| Stage | Sleeps | Shows |
|---|---|---|
| 1 | 30 s | that `margay5` comes back at all, and that both packs charge after it. If one is full or off, that part is not shown |
| 2 | then 3 × 60 s | that it does so again |
| 3 | then 2 × 600 s | whether something ends sleep early |

- One start of the script for all of it. Everything is checked again directly before each sleep. It stops at the first difference, or if the processors ran for more than half of a sleep.
- **Not covered:** modem on, dock, cable in, power key, sleep of hours, picture and touch (the owner looks), Bluetooth, sound, sensors, cameras.
- **Way back:** nothing is installed or changed. The alarm is cleared. If the phone stays dark: power key once, a minute, then hold it. Afterwards `suspend-session result` says that it failed.
- **Then, each with its own release:** an hour of s2idle for the current, the modem, `pm_test` for deep. Deep itself last, and only if s2idle leaves something to gain.

**Energy in sleep** can only come from the charge counters, one for each pack. A current read after waking says nothing about sleep.

- **What the gauges say (#138):** `qcom-battmgr-bat/charge_counter` 1043 of 1697 mAh at 62 %, `oneli-flip/charge_now` 253 of 396 at 64 %. So both stand for the charge that is left. `current_now` is negative while a pack gives, in both. `power_now` of the main pack does not fit its own voltage and current and is not read.
- Over 8 hours on 31 December the added up current was 601 and 151 mAh, the gauges fell by about 654 and 143 (the start at 100 % is [INFERRED] there). 9 % and 5 % apart, so the 10 % below are about right. It is no check: the start was not read. `power-snapshot validate` makes one, awake, and without it the collector gives no Wh and no W.
- **The main counter is coarse.** On 31 December it moved by 19 to 24 mAh at once, the flip counter by 1 ([#138](https://github.com/Drzet/razr2022_nuc/issues/138)). 24 is the largest that was seen, not a promise.

  | 906 s, screen on, no baseline | Counter | By division | What the steps leave open | Current read, mean |
  |---|---|---|---|---|
  | Main | 820 to 755 mAh | 258 mA | 163 to 354 mA | 274 mA |
  | Flip | 183 to 167 mAh | 63.6 mA | 60 to 68 mA | 63 mA |

  They fit, but 65 mAh are too few to check a counter with such steps.
- A counter that stood still is not proof that its pack gave nothing. So energy needs the check of **both** counters, and at least five times their steps, 125 mAh together. Without that the collector shows both ends, the difference, the time and what the steps leave open, and no energy.
- Then each pack counts with its own voltage and from the moment it was read itself. **Wh and W are an estimate, no limits:** the voltage is the mean of both ends, in between it is not known. The range of the current holds the counters' tolerance only, their steps and 10 %.
- `validate` refuses if the phone slept, stood still, or the charger's driver reported something meanwhile.
- A reading counts only if voltage, current, temperature and percentage are possible at all. The ranges are those of flip's own driver (`sane()` in `oneli_policy.h`), for main's percentage 0 to 100.
- At the 90 mA of the night 125 mAh take about one and a half hours, at 20 mA more than six.
- No result with a cable, with an event of the charger's driver in between, or if one counter rises.

## Sources

| | |
|---|---|
| Our kernel | Drzet/linux `6ae444199945` with the 134 patches of `margay5`, all applied in order |
| Upstream | torvalds/linux `f69035c81d74`, 29 December |
| Motorola | kernel-msm `9511d6b2dc46`, kernel-devicetree `90fa7be1db5b`: Android 12 release, not the phone's own Android 14 |
| `diting` | royka1/diting-ubuntu `e6dca265ed0d` |
| `liuqin` | Seeker0472/liuqin-nixos `ed3f04cbe0e4` |
| Other chips | the issues linked above. 46 and 29 were seen only as search results, 62 as a stored copy of November |

**Checked:** the candidate compiles as a single file on the full `margay5` tree, without warnings, and applies. 106 tests pass, ten of them built on the phone's own numbers. Guards were taken out one at a time, the tests noticed all but one, which a second guard covers. **Not checked:** anything on the phone, apart from the format of `ddr_stats`, which its own lines confirm.
