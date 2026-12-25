# ADSP audio reset: find the step · task · 25 December 2026 · Astra

**DONE, 25 December: all five steps pass. [Review](../evidence/adsp-probe-review-2026-12-25.md). Part 2 is replaced by item 2 of the [queue](../NEXT_TASKS.md).**

**Goal: name the one step after which the phone resets, in one run, without a new image.** Sound comes after that.

**Agent:** audio. **Branch:** new `claude/adsp-probe`, from `claude/inner-touch` (it has the cat5 scripts for in1 and in2). Read first: the [roadmap](https://github.com/Drzet/razr2022_nuc/blob/11b18db57195037a03c59f52c38156e8444ee06b/docs/handoffs/oneli-dp-audio-roadmap.md) and the [race handoff](oneli-adsp-audio-race.md).

## What is known

| | |
|---|---|
| Audio group blocked | 3 of 3 starts clean (21 December) |
| Audio allowed, FastRPC blocked | reset at once |
| Audio with patches 0031 to 0034 | still resets, the 5 s timeout is gone |
| Since then | audio is left out of every build. **Never tried again with the PID 1 guard**, so both faults were mixed |
| FastRPC and its ADSP streams 0x1803 to 0x1805 | in the later builds without this reset |

## New from the source (6ae44419), read by Astra

1. **At load, only one message goes to the ADSP: `GET_SPF_STATE`.** `q6prm`, `q6prm_clocks`, `q6apm_dai` and the port driver send nothing in their probes. The clocks would, but all their users are switched off in our device tree. So the roadmap's "clock service, first real request" does not happen at load.
2. **Right after that message `snd_q6apm` creates its child devices, and creating `dais` attaches memory stream 0x1801 to the SMMU.** The kernel does that when the device is added (`BUS_NOTIFY_ADD_DEVICE`), before `q6apm_dai` is loaded. Loading module by module would therefore blame `snd_q6apm` for either of two very different causes.
3. **This fits the logs [INFERRED]:** without 0034 the reset came just after the 5 s wait, with 0034 earlier. Both times the attach is next. Against it: the neighbouring streams attach without harm.
4. **Audio modules cannot be added to the installed kernel.** They switch on `SND_SOC_TOPOLOGY`, which changes the size of `struct snd_soc_dai_link`, and `snd-soc-core` is already loaded without it.

## Part 1, write now

**a. Two modules, built on cat5 against the kernel folder of the kernel that runs (in2, or in1). No image, no flash, nothing in `/lib/modules`.**
- `apr.ko`: `drivers/soc/qcom/apr.c` with 0034 and 0035.
- `oneli-spf.ko`, new and small, **without any sound code**: binds `qcom,q6apm` on that bus and does one step per write to a control file. It must accept replies before its own data is ready, as in 0031.

| Step | Does | A reset here means |
|---|---|---|
| 1 | load `apr`: channel, service lookup, devices. No message | service bus or its start-up handling |
| 2 | load `oneli-spf`: bind only | as 1 |
| 3 | send `GET_SPF_STATE`, print answer and time | the ADSP's audio service |
| 4 | create `bedais` (no memory stream) | not expected, control for 5 |
| 5 | create `dais`: attaches 0x1801, no driver bound | **the memory stream, the best lead** |
| none | all five pass | the sound framework or the parallel start, see part 2 |

**b. One script on cat5, one command for the owner,** phone on cat5 USB, not in the dock:
- **First save the old evidence, read-only:** the journals of the audio starts are still only on the phone and may be deleted by age. Copy the saved starts to cat5 with the journal command of the [run sheet](oneli-cold-start-prep-2026-12-22.md) and run `bootlog.py --audio`. The three are `054f342d`, `f120c654`, `18adf423`. Also `/sys/fs/pstore`, `/var/lib/systemd/pstore`, and whether ramoops is registered.
- Then the steps, 60 s apart. Before each: a line on the phone's kernel log and on cat5, `sync`, journal flushed. Kernel log followed live over USB. After each: ADSP still `running`, battery reading still changing, USB link alive.
- Before the start: running kernel and its modules by content, `boot_a` by content, both batteries as in `packs`, none of the audio modules loaded.
- **Stop at the first reset, ADSP fault or lost battery reading.** Name the step, collect journal, pstore and start reason after the phone is back. At most one repeat, and only of the step that failed.
- The modules live in `/run`, so every restart removes them. Never unload them, end with an ordinary restart. ADSP recovery stays on.

**c. Tests with stand-ins:** each step fails in turn, phone gone, ADSP down but phone alive, wrong kernel, wrong module version, second run refused. Compile both modules with `W=1`.

**RELEASED once a to c are done and pass, without asking again: this one run** (with the one repeat above). The owner must be told before the start: save open work, the phone may restart by itself. Nothing on it is changed.

## Part 2, after the result, offline

- **Step 5:** compare with what Motorola's kernel does with 0x1801, then a minimal fix. Not by leaving the stream out for good: playback needs it.
- **Step 3:** wait until the audio service is ready. Pinned candidates: the readiness polling by Shawn Guo and [kernel-topics 2559](https://github.com/qualcomm-linux/kernel-topics/pull/2559).
- **Steps 1 or 2:** then 0036 is worth a look, not before.
- **None:** recipe on top of the installed kernel with the audio modules built and blocked from automatic loading, loaded by hand in one RAM start. Own release name.
- Either way: our 0034 is our own version. The upstream text is now public in [kernel-topics 2092](https://github.com/qualcomm-linux/kernel-topics/pull/2092). Compare, and take that one if it fits.
- Sound card node, topology and profile of the roadmap (steps 1 and 3 to 6) stay as they are and wait for this. The monitor announces audio, that part is done.

No build of a kernel image and no shared device tree change is released.
