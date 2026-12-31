# One disconnected USB comparison on margay5

kernel · #136, #137, #138, #101, #44. **Review only. No phone run released.**
Power lead chose USB after the accepted four-hour capture. This tests awake
drain and cluster entry separately. No system sleep, driver change, service
installation or persistent policy. The only device write is to
`/sys/bus/platform/devices/a600000.usb/power/control`.

## Offline

From this directory at the reviewed revision, run `python3 -IB test_aba.py`.
24 host tests with fixtures, the real pinned #141 comparison code, temporary
files, real SIGTERM and a killed worker. No device, systemd session, real
counter validation or dock test. The collector must match #141 at
`2c95ae45fedb02f006273d811f0ac179bc49f782`. A changed collector needs review.

## Only after coordinator release and the owner's yes

Use the reviewed checkout, from this directory, on the local terminal.
Keep the existing workload and logging unchanged. Close agents, Remote Control,
SSH and transfers. No USB SSH, no cables or wireless power, including at launch.
Do not change radios, charging or sleep settings. Both packs on direct discharge,
20% or more, 10–40 °C per gauge are conservative trial limits.
The check verifies the #138 kernel release and build number, not an image hash
or qualification. The installed build has no pass record.

```sh
sudo /usr/bin/python3 -IB "$PWD/usb-aba" check
```

If it passes, launch once. Lock the phone within 60 seconds. Leave it untouched
and disconnected for ten minutes. A stopped or failed session is a result.
Do not remove the output directory or repeat.

```sh
sudo systemd-run --unit=oneli-usb-aba --collect /usr/bin/python3 -IB "$PWD/usb-aba" approved-session
```

60 s to lock, then on → auto → on. Each leg has 15 s to settle and 120 s
to measure. Nominal 465 s plus snapshot and processing time. Worker alarm
at 530 s and parent at 540 s. Reject negative, unreadable or ≥15 s autosuspend
delay. Stop if screens, power, USB, log or guarded conditions change.
Checks every 5 s plus endpoints cannot exclude a brief transition. USB supply
event counts must also agree. A stale device role can mean none (#101).
Require absent partner, detached UDC, no downstream devices and both supplies
offline too. Physical unplugging is essential. No controller register reads.

```sh
sudo journalctl -u oneli-usb-aba -b --no-pager -n 12
sudo /usr/bin/python3 -IB "$PWD/usb-aba" results
sudo /usr/bin/python3 -IB "$PWD/usb-aba" clear
```

Require successful unit exit and clear before any cable. Keep
`/var/lib/oneli-usb-aba` private. Only relay reviewed numbers. The six
endpoint files retain all #141 pieces including PCIe, USB domain, Bluetooth
UART IRQs, QoS, reference and child counts where exposed. Each leg JSON adds
both path endpoints, runtime milliseconds, per-CPU timer deltas and interval,
CPU ticks, softirqs, idle rejection and cluster rows, APSS, DDR, and 12 paired
main/flip samples at 5, 15, …, 115 s. Mean mW uses the sum of each pack's
negative µA times its own µV divided by 10⁹. This is a sampled estimate,
not integrated energy. Sampling adds work equally to all legs. Main counter
steps of 19–24 mAh are too coarse. DDR 0xd0 is never counted as sleep.

Require ≥99% runtime suspended in B, ≥99% active in both controls, and both
USB consumer requests zero in B and restored in A2. See the
[paths and source audit](../../../../docs/evidence/power-collapse-audit.md).
Missing rows, active B or residual votes stop the session as inconclusive.
Inspect the saved endpoint before proposing another test. Compare A1 and A2
first. If drift is comparable to the effect, samples are noisy, CPU workload,
radios, BT, PCIe or IRQ activity differ materially, make no attribution.
Lower draw with unchanged S1 supports an awake cost only. Reversible S1/APSS
entry merits investigation alongside timer changes. No measurable effect
lowers USB priority. Timer totals cannot show the next deadline or owner.

### Reading the relay summary

A completed run establishes the primary USB comparison only. Missing, reset,
changed or implausible secondary counters do not cancel A2. The private files
retain the original readings and comparison reasons. An unavailable metric
cannot support a claim about sleep, activity or attribution. In particular,
a short sum of frequency times does not establish DDR sleep. No sleep is
imputed for the difference. An intact zero record means no recorded entry.

Relay only the numeric and fixed-label output of `results`. Softirqs and
non-console GENI UART IRQs are counts over each leg. The UART sum cannot
identify Bluetooth alone. The Bluetooth runtime device follows UART20 in
[Oneli](https://github.com/Drzet/linux/blob/6ae444199945/arch/arm64/boot/dts/qcom/sm8475-motorola-oneli.dts)
and [SM8450](https://github.com/Drzet/linux/blob/6ae444199945/arch/arm64/boot/dts/qcom/sm8450.dtsi).
Runtime pairs give start>end and active ms. USB GDSC only gives endpoint states.
CPU busy excludes idle and iowait. Idle seconds and rejected entries sum
cpuidle states per CPU. QoS 0 means unrestricted, n/a means no latency allowed.
Radio consistency covers the observed endpoint fields only. Drift and sample
SD warnings compare each against the absolute contrast. These are screens
for uncertainty, not significance tests. Silence does not establish causality.

## Stop and recovery

```sh
sudo systemctl stop oneli-usb-aba
sudo cat /sys/bus/platform/devices/a600000.usb/power/{control,runtime_status}
```

The worker restores on exit, errors and handled signals. A separate waiting
parent retries if the worker dies with the same-boot restore marker armed.
Both check on and active. Neither can guarantee recovery from a kernel hang,
loss of both processes or a failed sysfs write. Stay unplugged on any failure.
Only if the unit is stopped, the original state was verified on in this boot
and the trial left auto, restore locally in Bash and check again.

```sh
sudo sh -ec 'cd /sys/bus/platform/devices/a600000.usb/power && echo on > control && test "$(cat control)" = on && test "$(cat runtime_status)" = active && echo restored'
```

If uncertain or unsuccessful, stop and refer to coordinator. No reboot,
role forcing, charger swap or dock attempt as recovery.

## Reconnection needs a separately approved window

After successful completion, in the same boot, use the local terminal.
Run each indicator check once after the connection settles. Stop at the
first error, L2, wake, data or role fault. The script never switches roles.

1. With no cable, require `sudo /usr/bin/python3 -IB "$PWD/usb-aba" clear`.
2. Wall charger, verify main charging and supervised flip charging with
   `sudo /usr/bin/python3 -IB "$PWD/usb-aba" charger`. A full or inhibited
   pack leaves that check unproven. Never force charging.
3. Unplug, require clear again, then attach cat5. Confirm new enumeration
   on cat5 and run `sudo /usr/bin/python3 -IB "$PWD/usb-aba" gadget`.
   If missing, leave connected for the #101 readout. No wake command.
4. No USB SSH, open transfers or pending traffic (#44). If unsure stop.
   Disconnect cat5, wait for clear again. Attach the known dock with monitor,
   USB input and live Ethernet. Run `sudo /usr/bin/python3 -IB "$PWD/usb-aba" dock`.
   Confirm actual picture, keyboard input and wired data separately. Host,
   downstream USB, enabled DP and carrier indicators alone cannot prove I/O.
