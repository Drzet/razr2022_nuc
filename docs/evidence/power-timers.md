# Timer deadlines and cluster idle on margay5 · #137

**Leading periodic candidate [INFERRED]** — WCN6855's ordinary ath11k status-ring timer. At 250 Hz its nominal timer-wheel deadline fits S0 and misses S1 by just 659 µs. No callback counts or effective image config were supplied. See saved A1 below for the partial USB result. No timer, radio, kernel or firmware change is selected.

## What the accepted capture establishes

[31 December, 13:32–17:32 UTC](https://github.com/Drzet/razr2022_nuc/issues/138#issuecomment-8261765196), 14,400 s awake. Wi-Fi context differed at the endpoints. This is one observation, with no matched intervention. The 906 s gauge calibration is separate.

| Reported | Computed interpretation |
|---|---|
| S0 601,250 entries, 6140 s, 10,265 rejected | 42.64% of elapsed, 41.75 uses/s and 10.21 ms accounted per use. Rejected averaged 0.713/s. These are software counters, not a distribution of actual hardware durations. |
| S1 no entries, APSS no entry, cxsd/aosd/ddr unchanged | No recorded deep transition. No published S1 rejection delta. Zero entries cannot distinguish no selection from attempts later rejected. |
| Per-core deep idle 88–91%, arch_timer about 200/s | About 2.88 million summed interrupts. Their reciprocal mean is 5 ms, with no order, alignment, owner, or indication of whether any CPU was asleep. |
| Disconnected USB always active, 1000/2500 MB/s, BWMON peak 2086, PCIe peak 500 | USB led the reported EBI peaks here, unlike the earlier lit sample. A request for bandwidth is neither measured traffic nor a timer. DDR at 1555 MHz for 99.91% of elapsed. |

A deadline **always** within 5 ms at cluster selection would also fail S0. The many S0 uses contradict that simple explanation. Bursts on active cores, periodic work and unrelated IRQs can coexist. At 250 Hz, multiplying the residual 9–12% across eight CPUs by tick rate gives 180–240/s. This is only a scale check. Shallower idle is included, scheduler ticks can stop and a tick can share an interrupt with other callbacks. Do not subtract that estimate from 200.

## Why ath11k stands out

All kernel paths below refer to [Drzet/linux 6ae444199945](https://github.com/Drzet/linux/tree/6ae444199945). The [Oneli ath11k patch](../../tools/native-shell/patches/0018-ath11k-nm-modem-param.patch) edits qmi.c. It leaves this timer path intact.

1. [core.c](https://github.com/Drzet/linux/blob/6ae444199945/drivers/net/wireless/ath/ath11k/core.c) sets rxdma1_enable false on WCN6855 hw2.0 and hw2.1. [core.h](https://github.com/Drzet/linux/blob/6ae444199945/drivers/net/wireless/ath/ath11k/core.h) defines ATH11K_MON_TIMER_INTERVAL as 10 ms.
2. In [mac.c](https://github.com/Drzet/linux/blob/6ae444199945/drivers/net/wireless/ath/ath11k/mac.c), ath11k_mac_op_start requests the default monitor status filter for reception statistics. ath11k_mac_config_mon_status_default(true) arms mon_reap_timer on this path. No user monitor-mode session is required.
3. [dp_rx.c](https://github.com/Drzet/linux/blob/6ae444199945/drivers/net/wireless/ath/ath11k/dp_rx.c) sets up the timer with flags 0, neither pinned nor deferrable. ath11k_dp_service_mon_ring services the rings and rearms from current jiffies even without a traffic test. The false filter call alone does not cancel it. Explicit deletion paths exist in packet-log stop with stop_timer true and in teardown. Do not equate disassociation, powersave or a context mismatch with timer cancellation.
4. [jiffies.h](https://github.com/Drzet/linux/blob/6ae444199945/include/linux/jiffies.h) rounds 10 ms up to three ticks at HZ=250. [timer.c](https://github.com/Drzet/linux/blob/6ae444199945/kernel/time/timer.c) calc_wheel_index chooses level zero for this short delay. calc_index adds one to the expiry tick. For current jiffies J the bucket is J+4. With a current tick base the nominal remaining interval is over 12 and at most 16 ms, before service delays. At HZ=100 the same calculation gives a bucket two ticks away, up to 20 ms. The distinction matters.
5. [INFERRED] With prompt continuous rearming, if that deadline reaches the cluster's earliest clockevent each time, S1 cannot qualify while S0 can. Timer migration, broadcast, CPU availability, dispatch lag and the gap between expiry and rearm matter. Even ideal four-tick spacing gives only 62.5 callbacks/s. One callback is not one new hardware IRQ. This hypothesis targets the **longest available gap**, not the entire IRQ total. Earlier margay3 APSS activity in #138 is a counterexample to assuming an invariant block merely from the chip model.

## Clockevent path and alternatives

- drivers/clocksource/arm_arch_timer.c registers a per-CPU PPI. timer_handler checks status, masks the event and calls the installed event handler. The DT's 19.2 MHz frequency is a counter rate. sm8450.dtsi omits always-on on this timer and marks core sleep local-timer-stop. Check the effective broadcast path before attributing each local interrupt to that CPU's own workload.
- In high-resolution mode kernel/time/hrtimer.c increments nr_events in hrtimer_interrupt, runs due hard callbacks and can defer soft callbacks. Multiple expiries can share a dispatch. tick-sched.c uses tick_nohz_handler for the scheduler timer. It forwards by TICK_NSEC while ticking and can also service a programmed one-shot deadline when stopped. Counting that callback alone overstates regular ticks.
- kernel/sched/idle.c asks the idle governor whether to stop the tick. can_stop_idle_tick and tick_nohz_next_event consider rescheduling, pending softirq work, RCU, irq_work and the timer wheel. A retained 4 ms tick would preclude both cluster states at that decision. A stopped tick does not remove other deadlines.
- kernel/time/timer.c runs wheel callbacks via TIMER softirq, including delayed_work_timer_fn in kernel/workqueue.c. HRTIMER softirq omits hard callbacks. Neither softirq counts functions. [INFERRED] A sustained four-tick rearm would suggest roughly 900,000 timer-wheel services over four hours under ideal timing. A very small TIMER delta would challenge that cadence. A large one cannot identify ath11k.
- Userspace timeout sources include hrtimer_wakeup for sleeps, timerfd_tmrproc in fs/timerfd.c and posix_timer_fn in kernel/time/posix-timers.c. The generic callback does not identify a process. The repository's [orientation service](../../tools/sensors/rotation/oneli-orientation.c) schedules look every second. Its presence in source does not establish activity during the capture.
- drivers/bluetooth/hci_qca.c uses 100 ms IBS wake retransmission and 2000 ms host TX idle defaults, conditional on protocol state. The UART's 19 IRQ/s are separate from arch_timer. [Flip gauge](../HARDWARE.md) is on 988000 I²C. The flip driver has 1 s and 10 s polling paths, and the standing log has 10 s samples. A burst of transfers can generate multiple IRQs. No basis for treating 5.5 IRQ/s as 5.5 periodic polls. drivers/soc/qcom/icc-bwmon.c has a 4 ms hardware sample window with threshold interrupts, not a 250 Hz CPU polling job.

## Interpret paired counters before assigning cause

[Cluster source analysis](power-collapse-audit.md) gives the full rejection paths. cpuidle_enter saves the local clockevent's next_event after tick selection. drivers/pmdomain/governor.c checks the earliest across online CPUs before the final pending-IPI check. These are **predicted** windows and latency allowances.

| State | Earliest deadline must be at least | Permitted combined latency must be at least |
|---|---:|---:|
| S0 | 5309 + 1050 = 6359 µs | 1050 + 2500 = 3550 µs |
| S1 | 13959 + 2700 = 16659 µs | 2700 + 3500 = 6200 µs |

- A sustained effective limit from 3550 to below 6200 µs could select S0 alone even with long gaps. Per-CPU sysfs 0 means no user limit, n/a means a zero request. Global and in-kernel constraints may differ. A reading at either endpoint cannot exclude intermittent constraints.
- S0 Above counts shorter-than-target intervals. S0 Below counts intervals reaching S1's time target after S0 was chosen. Many Below events favour unexpected slack or a latency cap over a rigid observed 16 ms ceiling. Few Below events fit short gaps but do not identify their cause. The four-hour extract omitted both. See saved A1 below.
- If S1 rejected grew, investigate PRE_OFF and PSCI return before concluding starvation. Governor refusal alone does not increment Rejected. Runtime PSCI correction also increments a CPU rejection. Excess cluster rejects over complete CPU rejects would point upstream of that correction, subject to skew. The original [collector](../../tools/native-shell/optional/power-suspend/power-snapshot) sums IRQ vectors. Lost per-CPU order cannot be reconstructed.
- PCIe qcom_pcie_probe retains a runtime reference on successful probe. qcom_pcie_icc_opp_update uses negotiated width and speed for a peak request. pm_runtime active proves neither traffic nor absence of ASPM. The system-suspend noirq bandwidth path did not run. An APPS RSC PRE_OFF notifier, if attached, can reject busy active TCS or failed rpmh_flush. A standing bandwidth request is not an in-flight transaction. ALC's command-db VCD remains ordering metadata. No owner-specific readback or new justification for firmware commands.

## Saved A1 · power-collapse · #137

[USB on, one window](https://github.com/Drzet/razr2022_nuc/issues/136#issuecomment-8268050401). The eight arch_timer counts sum to 28,193 in 120.21 s (234.53/s, individual CPUs 16.68–50.00/s). TIMER dispatched 19,873 times (165.32/s using that interval). [Wheel processing](https://github.com/Drzet/linux/blob/6ae444199945/kernel/time/timer.c#L2416) can batch callbacks and service remote work. HRTIMER softirq zero leaves [hard hrtimers](https://github.com/Drzet/linux/blob/6ae444199945/kernel/time/hrtimer.c#L2244) uncounted. No wake fraction or callback owner follows from these totals.

S0 accounted for 54.218 of 120.04 s (45.17%, 4,992 uses, mean 10.86 ms, 85 refused). Above 601 and Below 278 compare [elapsed time from selection to power-on processing](https://github.com/Drzet/linux/blob/6ae444199945/drivers/pmdomain/core.c#L315) with the state thresholds. Below reached 16.659 ms in 278 cases (5.57% relative to uses). The original deadline and hardware dwell are unknown. S1 use and refusal both stayed zero. A governor veto leaves no rejection count. B-start confirmed both USB requests zero but supplied no matched residency interval. No repeat.

**[INFERRED] Rank by support.** First investigate the earliest programmed event. The cluster governor uses a deadline snapshot, without fitting a history of S0 durations. Ath11k is the leading named candidate within that mechanism, conditional on actual HZ, arming and propagation. A fixed QoS ceiling also fits every S1 counter, but the saved extract shows no active limiting request and the [two global defaults](https://github.com/Drzet/linux/blob/6ae444199945/kernel/power/qos.c#L217) [allow S1](https://github.com/Drzet/linux/blob/6ae444199945/kernel/power/qos.c#L422). No evidence distinguishes a particular timer from QoS at a given decision.

| Decision in source order | Discriminating evidence at selection, using [DT timings](https://github.com/Drzet/linux/blob/6ae444199945/arch/arm64/boot/dts/qcom/sm8450.dtsi#L251) |
|---|---|
| [Generic governor](https://github.com/Drzet/linux/blob/6ae444199945/drivers/pmdomain/governor.c#L183) | A cached S0 ceiling already excludes S1. On recomputation a finite child max-off or attached device effective budget must **exceed** off + on. (3550, 6200] µs permits only S0. The [eight CPU children and RSC attachment](https://github.com/Drzet/linux/blob/6ae444199945/arch/arm64/boot/dts/qcom/sm8450.dtsi#L514) identify paths to check. Child budgets subtract child power-on latency (750 or 1550 µs) from a finite minimum. A negative max-off means unconstrained. |
| [Cache](https://github.com/Drzet/linux/blob/6ae444199945/drivers/pmdomain/governor.c#L301) | Device [QoS changes](https://github.com/Drzet/linux/blob/6ae444199945/drivers/pmdomain/core.c#L1116) mark data dirty and child recalculation invalidates parents. The cached index precedes the CPU loop. A short deadline choosing S0 does **not** latch S0 into this cache. [PSCI](https://github.com/Drzet/linux/blob/6ae444199945/drivers/cpuidle/cpuidle-psci-domain.c#L62) sets no MIN_RESIDENCY flag for the generic device wakeup filter. |
| [CPU governor](https://github.com/Drzet/linux/blob/6ae444199945/drivers/pmdomain/governor.c#L347) | With generic S1 allowed, the minimum of global CPU latency, system wakeup latency and each online domain CPU's raw resume limit in [3550, 6200) µs allows only S0. Exactly 6200 passes here. Per-CPU endpoint settings alone cannot settle this. |
| [Earliest clockevent](https://github.com/Drzet/linux/blob/6ae444199945/kernel/time/tick-sched.c#L1267) | With both QoS checks clear, [6359, 16659) µs remaining selects S0. A 16 ms deadline needs just 659 µs of additional elapsed time to register Below. Attribution requires the ath11k deadline to actually limit that minimum. Below weakens a rigid elapsed ceiling. |
| Final pending IPI | Vetoes entry altogether. With S1 allowed and at least 16659 µs left, this check cannot demote S1 to S0. |

No decision-time values survive in the published summary. No timer, QoS or firmware change follows.

## Configuration and a bounded later attribution method

The [builder](../../tools/native-shell/build-lynx.sh) starts with arm64 defconfig, adds desktop, **positive** producer entries, trim and extra options, then runs olddefconfig. The [historical config](../../tools/native-shell/configs/kernel.config) has HZ=250, NO_HZ_IDLE, HIGH_RES_TIMERS, MENU, PROC_FS, PERF_EVENTS and no FTRACE or KPROBES. Disabled producer lines are not copied by the union step. Neither this file nor a recipe hash identifies the running config.

**Missing evidence.** No retained cat5 image or build set was available in this workspace. The [offline reader](../../tools/native-shell/optional/power-collapse/timer-config.py) uses the existing cat5 build directory only. From the repository root on the build host:

```sh
python3 -I tools/native-shell/optional/power-collapse/timer-config.py
```

It checks the recipe, image digest against both manifest and build set, version banner and embedded IKCONFIG. Compare build number to #13. A different build or unverified boot digest leaves installed identity open. It prints selected settings and image identity only. Read-only, no restoration needed. A generated pack-v4 fixture and eight negative paths checked the reader offline. This does not validate the actual image.

**Later only, subject to review.** No new capture, experiment or phone task here.

1. The saved A1 summary is analysed above. The partial USB trial is closed.
2. If PROC_FS and high-resolution timers are available, a later bounded 30 s pair of timer_list summaries can compare per-CPU hres_active, nohz, nr_events, idle_calls, idle_sleeps and clockevent handler against arch_timer deltas. Read once per endpoint, no polling. Summarise locally without raw pointers. tick_stopped is instantaneous. Active hrtimers are a snapshot. mon_reap_timer is a wheel timer and will not appear individually. No callback identification claim from this method.
3. Only with confirmed event tracing and separate release, a private 10 s trace instance with fixed buffers (256 KiB per CPU), no live reader and automatic teardown could correlate timer_start bucket_expiry and timer_expire_entry for ath11k_dp_service_mon_ring with hrtimer_expire_entry, CPU idle and IRQ timing. Check event availability first. Discard overflowed intervals. Report only callback counts, gap bins around 6.359/16.659 ms and CPU totals. No raw task or address data. Expiry timing alone does not prove the governor saw that deadline. If events are absent, leave exact attribution open. No standalone build.
