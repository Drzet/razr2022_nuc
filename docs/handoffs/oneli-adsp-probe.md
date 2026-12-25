# ADSP audio reset: the probe · 25 December 2026

**RESULT, 25 December 17:48 to 17:54, on installed in2, one run: PASS. No step resets the phone.** All five done and quiet for 60 s each: service bus, bind, `GET_SPF_STATE`, `bedais`, `dais` with stream 0x1801 really attached (iommu group 30). ADSP running and battery readable throughout.

- **The best lead, attaching the memory stream, is not the cause by itself.** Nor is the query. [This start only, one time each.]
- The battery reading hardly varied, so a frozen reading could not be judged, only a failed one.
- Left are the parts not in the probe: the sound framework, `q6prm` with its clocks, `q6apm_dai`, the port driver, or the parallel start at boot. Next is part 2 of the task, case "none".
- The three old audio starts are saved on cat5 and contain **no ADSP fault message**. `old-starts` shows their last lines.
- The start before the run also showed `0x00004000` / `reboot`, the values noted for the old resets. No reset is known for that start, so the values alone probably do not mark one [INFERRED].

**First try at 17:41** stopped before any step: `bootlog.py` ran out of memory on cat5 with all starts at once. Fixed.

Answers the [task](https://github.com/Drzet/razr2022_nuc/blob/5088c6e88c246c00a3c2dd47ec751c4f32afb87f/docs/handoffs/oneli-adsp-probe.md) of queue `5088c6e8`, which releases the one run. Everything is in `tools/native-shell/optional/adsp-probe`.

| Command on cat5, phone on cat5 USB | Does |
|---|---|
| `adsp-probe go` | the whole run: kernel by content, two modules built, old logs saved, five steps of 60 s, ordinary restart. A second `go` is refused |
| `adsp-probe repeat` | once: 1 and 2 to get there, then only the step that failed |
| `adsp-probe collect` | only if the phone did not come back by itself: fetch what it left |

Results go to `~/oneli/private/adsp-probe` on cat5. The start logs go to `~/oneli/private/journal-*.json.gz`.

## How it decides

- **in2 or in1**, whichever runs. It must also be the one in `boot_a`, because a reset starts that one. The kernel folder must have the build ID of the running kernel.
- **Reset** = the phone comes back with another boot ID. Without a new ID it is a lost cable, and that is what it says.
- A reset that comes before the next step has begun belongs to the step before, marked "late".
- ADSP down, a fault in the kernel log, or a battery reading that fails or freezes: stop, step named. Crashes of the sensor or compute DSP do not count.
- Step 3 without a good answer does not stop the run: `snd_q6apm` ignores that too. It is named in the result.
- "Service not announced" or stream 0x1801 not really attached is a failed step, never a pass.

## Details that differ from the task

- The query is sent to the ADSP byte for byte as `snd_q6apm` sends it. `oneli-spf` answers "data not ready" (0031) differently: everything its callback needs is static and valid before it registers.
- `oneli-spf` cannot be unloaded. After an ADSP restart it refuses to bind again, so no step runs twice unnoticed.
- The attach at device creation (point 2 of the task) is confirmed in the source: `iommu_init_device()` calls the bus's `dma_configure` before any driver.

## Tests

| What | Result |
|---|---|
| Both modules, `W=1`, gcc 13 with a small kernel, gcc 14 with the desktop settings | no warning |
| `simulation/run`: the real modules in QEMU against a simulated ADSP and an SMMUv3, with lock checks. Answers ready, not ready, none, error, empty | 5 of 5, message identical, stream attached in step 5 and not in step 4 |
| `test-probe`: the script against a stand-in phone: reset at each step, late reset, phone gone, cable, ADSP down, ADSP restarted, oops, battery lost or frozen, wrong kernel, folder, modules or `boot_a`, second run and second repeat | all as expected, 37 phones |

**Not tested:** the real glink channel and the phone's own SMMU (the simulation has another type).
