# Monitoring candidate · Iris2 + thermal + flip battery · 23 December 2026

**Update, 23 December 20:09: installed on A together with the cover screen, on the owner's decision, as `iris3-cover2` (`c67bb9ad`).** Both logs run, the desktop has not been under sustained load. See the [cover handoff](oneli-cover-display.md). The build scripts on this branch now build that combination, so the names and the code pin below describe the original candidate without the cover, which was never built.

**One candidate, release `7.3.0-rc6-dpdiag-iris3-g6ae444199945-dirty`. Offline qualified, not built on cat5, not run on the phone.** Waits for Astra's release. No sustained load until section 4 is passed and reviewed.

Branch `claude/oneli-monitoring` from `79dbdc8c`, with `ecbc3669`, `683eaece` and `324c14c2` merged unchanged. The default build, shared scripts and Iris files are untouched. Code pin: **`e2f5eb4252613dace56f1bf873b2e2e7b990c269`**.

## 1. What changes against Iris2

| Part | Difference |
|---|---|
| Kernel patches | Iris 0001 to 0005 as before, plus thermal 0001 and 0002, plus pack 0001. Pack 0002 and DEBUG_FS are left out |
| Settings | **Only the release name.** ADC5, AMU and i2c-dev were already on in Iris2. DEBUG_KERNEL stays on, DMABUF_DEBUG off |
| Device tree | 11 sensor channels, flip battery bus on. Nothing else. 111,988 to 112,949 bytes, adapter limit 256 KiB |
| Ramdisk | Same inputs. PID 1 is `c14c1cfd`. `compare-image` checks each file against the real iris2 image on cat5 |
| Phone | Own module directory, `/usr/local/lib/oneli-packs`, two services. oneli6, firmware and desktop stay |

**Added to package P, because the integration record requires a warning on the actual desktop.** `wall` only reaches terminals. `oneli-flip-watch` now also sends a desktop message to the logged-in user, repeats it every 10 minutes and retries every minute until a desktop takes it. It also warns for the main battery at 45 °C and after two faulty readings in a row, and it reports recovery. On a kernel without the bus it says so once and ends.

**New: `oneli-heat-log`.** Every 10 s one line with both batteries, board sensors, surface estimate, chip temperature, and requested against real clocks, with boot and uptime. It takes the flip values from the flip log, so the gauge has **one** reader. It warns at 45 °C surface estimate and if the flip log stops.

Neither service changes a charger, clock, cooling or charging setting. They warn, they do not protect.

## 2. Offline evidence

| Check | Result |
|---|---|
| Full ARM64 build, Debian 13, real recipe | [run 51244505493](https://github.com/Drzet/razr2022_nuc/actions/runs/51244505493) passed, 26 patches. Image SHA-256 `14815c44dd056b25b7808309b38aa0e65ae2bf13951a10a3deaa601b746fe30a`, DTB `5dd03ac951c0…`. Evidence artifact 17625354688, until 23 March 2027 |
| Settings and device tree against an Iris2 control from the same recipe | Exactly the differences in section 1 |
| Module archive | 400 modules like Iris2, stamp `6dd8852ce8a881ed12033944d5be5ebe`, tar `54436a2a287e…`. Iris and board sensor drivers present and load by themselves |
| Services under systemd with emulated chips | [run 51244505347](https://github.com/Drzet/razr2022_nuc/actions/runs/51244505347) passed: 105 reads, 0 writes. Log survives restart and crash. 45 °C, lost chip, recovery, stopped log and missing bus all reached a stand-in desktop |
| Installer on a stand-in phone | Trial, keep, back and remove work. Six refusals work, among them broken monitoring and a damaged rollback set |
| Host tests | 10 monitoring, 9 flip log, 15 packs, 26 thermal, Iris suite |

**Not shown offline:** that the board sensors answer on this phone, that Plasma displays the message, and anything about real temperatures. The hosted image has no firmware blobs, was not kept, and must not be used. cat5 builds the real one. Its hash will differ.

## 3. Owner procedure

**A. Build on cat5.** Phone not needed. Saves the iris2 image and modules first, then compares the result with that image.

```
cd ~/oneli/razr2022_nuc && git fetch -q origin claude/oneli-monitoring && { [ -d ~/oneli/monitoring-src ] || git worktree add --detach ~/oneli/monitoring-src e2f5eb4252613dace56f1bf873b2e2e7b990c269; } && ~/oneli/monitoring-src/tools/native-shell/optional/monitoring/build-monitoring
```

Continue only on `RESULT: PASS`. Paste the output, it holds the real hashes.

**B. Trial from RAM.** Phone on cat5 USB, running iris2. The script asks for fastboot. Boot_a keeps iris2, so a restart goes back.

```
~/oneli/monitoring-src/tools/native-shell/optional/monitoring/install-monitoring
```

**C. Keep it**, only after `RESULT: trial passed`. It flashes and checks again.

```
~/oneli/monitoring-src/tools/native-shell/optional/monitoring/install-monitoring --keep
```

**D. In the dock**, close SSH sessions over USB first. In a terminal on the phone's desktop:

```
sudo /usr/local/lib/oneli-packs/oneli-flip-watch --test-alert
```

A message "Battery monitor test" must appear on the screen. Then:

```
sudo /usr/local/lib/oneli-packs/monitor-check
```

**Go back:** iris2 image, checked afterwards. Works from fastboot even if the candidate does not start.

```
~/oneli/monitoring-src/tools/native-shell/optional/monitoring/install-monitoring --back
```

- If a start hangs: hold power until off, start again. During the trial that is iris2.
- Second rollback: iris1 set in `~/oneli/private/iris/rollback-afd7e99b` with its replacement module, checked before and after the build, never written.
- `install-monitoring --remove` takes only the monitor off. Logs stay.

## 4. Before any sustained load

1. `monitor-check` passes on the normal desktop, and the test message was seen.
2. Network in the dock works. The installer already repeats the short decode.
3. **Cold and idle:** `sudo /usr/local/lib/oneli-packs/oneli-thermal`. The board sensors should be within a few degrees of each other. Name any that is far off.
4. **Ordinary use, no added load:** measure both halves outside with a thermometer, once cool and once warm, and note the time.
5. Two days of ordinary use, then `sudo /usr/local/lib/oneli-packs/oneli-heat-log --analyse`. Paste the output.

Stop the load at 45 °C on either battery or the estimate, on a lost reading, or if the flip battery charges.

## 5. Does something outside Linux hold the temperature down?

**Not answered. The evidence so far leans against a 40 °C limit.**

- The RAM run started at 39.6 °C and fell to 37.5, 36.8 and 36.6 °C after 248, 395 and 461 s. That fits simple cooling towards about 36 °C with a time constant near 280 s. Run backwards, one to five minutes between shutdown and first sample give about 40 to 46 °C at the end of decoding **[INFERRED]**. Four rounded points and different conditions while off: a hint, not a measurement.
- 39.6 °C was therefore no plateau. It was the first sample.

| Possible regulator | Acts on | Visible as |
|---|---|---|
| Linux thermal zones | chip temperature | `cap` below maximum, `linux_cooling` |
| CPU clock hardware (LMh), set up by firmware | chip temperature, possibly battery current | real clock below requested, `events` |
| GPU controller firmware | GPU | GPU real below requested |
| ADSP charging control | main battery | `main_ma`, not a clock |
| Motorola's 40 °C policy | surface estimate | runs in Android only |

No reader of the flip gauge outside Linux was found, and its bus was off in Linux. A firmware limit would more likely follow a board sensor or the chip **[INFERRED]**.

**Method of `--analyse`:** it uses only moments with at least 90 % of the maximum clock requested and no Linux cap, and compares real with requested clock between cooler and warmer flip battery **at the same chip temperature**. A finding needs 20 samples in three separate 5-minute blocks on each side and a loss of 5 points. Otherwise it says "no answer". A finding shows a limit, not which sensor causes it, because battery, board and case warm up together. Main battery current is logged beside it, since low voltage or high current can also slow the chip.

One sample every 10 s misses short dips. `events` counts them between samples.

## 6. Open

- Board sensors may not answer if firmware owns the ADC. Then the estimate is missing and `monitor-check` still passes, but it lists them as `?`. Step 3 decides.
- `conn_therm` is not confirmed as fitted. It is not part of the estimate.
- The estimate lacks two modem sensors, 26 % of Motorola's formula.
- Pack 0002 is left out as decided. Both logs correct main battery values below 0 °C themselves.
