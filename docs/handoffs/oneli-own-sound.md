# The phone's own microphones, then its loudspeaker

Queue `fa52c04a`, then `ca8c35db`, item 6. Branch `claude/own-sound`, on `claude/dp-sound` and `claude/inner-touch` `c316acef`. Files: `tools/native-shell/optional/own-sound/` and `speaker/` next to it.

**State, 26 December: `mic go` passed. `speaker go` ran twice (25 December, 23:12 and 23:31): everything on, no reset, but the ADSP took no sound. The third run, which diagnoses itself, is written and tested offline, not released, not run.** It refuses until Astra adds the file `released-speaker` next to it, **beginning with `3 runs`**: the two done are counted on cat5.

## Why both sides of every pair are the same

**Each pair delivers one microphone, read twice** [RECORDED, `pairs` on cat5 on the recordings of `mic go`, 25 December 22:38]. All eight inputs together gave three microphones.

| Pair | Identical samples | Likeness of the noise in quiet moments | |
|---|---|---|---|
| 0/1 | 33.5 % | 0.999 | one microphone |
| 2/3 | 25.2 % | 0.999 | one microphone |
| 4/5 | 5.9 % | 1.000 | one microphone |
| 6/7 | | | silent |

- Two microphones would have noise of their own. The small differences do not contradict this: in a rough calculation, one bit stream read one clock step apart also gave only 41 % identical samples.
- **Not our path** [SOURCE]: input selection, clock pins, data pins and the two channels were compared with mainline's SM8450 board and stock's pin tables. Nothing in them copies one side to the other.
- **Stock records from 1, 3 and 5**, one per pair: `mic1`, `mic2`, `mic3`. Input 2 is only in `dmic5` and `ultrasound-mic`, input 6 only in `dmic4` [RECORDED, oneli's own mixer file].
- **Stock's list has four entries, the fourth is a copy of the second**: same place, same direction [RECORDED, `pairs`, 25 December 22:40]. All four places are digit for digit those of the sister phone eqs, another body shape, so the list was probably taken over from there. It supports nothing about where oneli's microphones sit, and little about their number.

**Why both sides read the same microphone** [INFERRED]: on the edge where no microphone drives the wire, it keeps its level. The other possibility, both sides reading the same edge, would give the same recordings and could hide a microphone on input 2. No source names such a microphone apart from the ultrasound path, so no run is proposed for it.

**For use:** 1, 3 and 5.

## Corrections to the queue

| Queue | Found |
|---|---|
| Second amplifier enable GPIO87, GPIO88 on DVT1b | **GPIO88 on this phone.** Stock's `cape-audio-moto-oneli-dvt1b.dts` lists board IDs B1B0, B2A0 and **C000**, and C000 is ours. GPIO87 is only for EVT1 (A100) [SOURCE] |
| LPASS macros, pins and WSA883x not in in3 | **They are in its configuration as modules** [CHECKED in the configuration, the script checks the phone]. Missing are only `q6prm`, `q6prm-clocks`, SoundWire's Qualcomm driver and the device tree nodes |
| L6C 1.8 V | Our device tree does not name L6C, no driver of ours uses it. Stock's sound card asks for 1.8 V, but stock's regulator allows 3.008 V and **starts with 2.96 V**. So we set the range to exactly 1.8 V and the script checks it before and during the recording |

## Build or /run

**Neither needs a kernel build.** in3 has `CONFIG_OF_OVERLAY`, so nodes can be added to the running device tree.

| Part | From |
|---|---|
| `q6prm`, `q6prm-clocks`, card and stream modules as in dp-sound | `/run`, built on cat5 against in3 |
| Audio pins, VA macro (microphones), WSA macro, WSA883x | in3's own modules, loaded once their node is on |
| Device tree nodes | `/run`, `oneli-parts.ko`, made for exactly in3's tree. Every node number is compared with the running tree first |
| SoundWire controller (loudspeaker only) | `/run`, compiles as a separate module [CHECKED with gcc 14] |

## Two dangers found

1. **A refused clock is ignored by the kernel** [CHECKED in QEMU with the real driver]. If the ADSP says no to a clock, `pm_clk_resume()` logs an error and goes on, and the macro driver then reads its registers without a clock: the known silent reset. Waiting for `q6prm` is therefore not enough. `oneli-parts` asks for all four clocks itself, checks each answer, keeps them on until the restart, and refuses to switch on pins or macro otherwise.
2. **Without routes from each microphone to `vdd-micb` a recording runs, but the microphones have no supply.** It would have looked like "not fitted". The routes are in, and the script reads the state of L6C during the recording. Without supply it gives no verdict.

## Microphones: `mic go`

Phone on cat5 USB, no dock, no display needed. About 14 minutes, one restart at the end. The owner confirms once, reads aloud for 30 seconds once, and logs in after the restart.

| Step | |
|---|---|
| 1 to 6 | as in dp-sound, 15 s look each, known from the probe |
| 7, 8 | `q6prm`, `q6prm-clocks` |
| 9 | parts: L6C at 1.8 V and off, everything else still off |
| 10 | the four clocks, each answer checked |
| 11 | pins on, first use of audio registers |
| 12 | VA macro on |
| 13 to 15 | card, topology `mic-tplg.bin` (as in SM8450-HDK, microphones only), DisplayPort link off |
| 16 | all eight inputs, in pairs, 6 s each |

Checks, stop rules, restart and `collect` as in dp-sound. The path is the one of mainline's SM8450 reference board: microphones to VA macro, no SoundWire, no codec. Clock 2.4 MHz as stock records with.

**Result per input:** MICROPHONE, NOTHING, or SAME AS ITS NEIGHBOUR (two inputs share a wire, so a missing one can repeat the other). The recordings stay in `~/oneli/private`, they hold the owner's voice.

## Which amplifier, which microphones: `stock-audio`

Reads Motorola's own mixer files. `stock-audio phone` takes them from the phone's `super`, opened for reading only (about 1 GB over USB, one minute, no restart, any kernel). `stock-audio file IMAGE` does it from an unpacked super image without the phone. Not reachable from here: the stock mirror is blocked.

- Earpiece: the one amplifier in stock's path `handset`. Loudspeaker: the other one in `speaker`. If that is not exactly one each, or if files disagree: "NOT DECIDED", and no tone.
- **Do not guess from the names.** On Motorola's sister phone eqs (LineageOS mixer file) `SpkrLeft` is the earpiece, and `speaker-mono` plays through it too. For oneli this proves nothing.

## Loudspeakers: `speaker go`, third run

**The cause of the hang is not known.** The run has to show it. Phone on cat5 USB, no dock, on in3. About 12 minutes, one restart at the end. No kernel build. If `margay1` is installed first, the script refuses and the run has to be rebuilt.

| Step | |
|---|---|
| 1 to 13 | as before, 15 s look each |
| 14 | SoundWire and both amplifiers. The bottom one (address 2) must answer. **If the defective top one does not, the sound link is made without it**: linked to a dead amplifier nothing would play at all |
| 15 to 17 | card, topology with playback and recording |
| 18 | **silent test**, no question to the owner, up to 2 minutes |
| 19 to 21 | only if sound moves: up to three tones, right channel, -40, -30, -20 dB, each with a yes of its own |

**Setup: ordinary stereo of the reference board** (owner's decision, 25 December 23:14): both amplifiers, its routes, its mixer settings. What is still ours, and why:

- enable pins GPIO1 and GPIO88
- a copy of the SoundWire node, every property unchanged: the original carries no number, an overlay cannot give it one, and the sound link has to name it
- fixed SoundWire ports, the same numbers as on the reference board. It gets them by switching the compander and boost on. We keep both off, because with the compander the gain is no longer fixed at -3 dB

### Step 18: the ways, in this order, up to the first in which sound moves

| Way | Question |
|---|---|
| `ordinary` | filled first, then started, as every program does it. **Not tried yet:** both runs started first |
| `startfirst` | as in the two runs, now in stereo |
| `recordalone` | comparison: does the known recording work on this card, now? |
| `short` | buffers of 20 ms |
| `recording` | playback while a recording runs |
| `clear` | frame counter cleared while it hangs, see below |
| `older` | the two older clocks of the loudspeaker part (0x305, 0x306) as well |

A way that moves is used for the tones. If the ADSP stops answering commands, no further way is tried.

### What is saved in each way, one second after the start

In `do-18.txt`, line by line while it happens, so a reset does not take it along. The part worth reading is printed at the end as `diagnosis`.

- **Every answer of the ADSP**, also the refusal of a buffer that the driver drops, plus each buffer sent and whether both graphs were joined. This needs `diag.patch` on `q6apm.c`: only in this run's module, applied after the sources are checked, never for an installed kernel.
- **Registers of VA macro, WSA macro and SoundWire as the hardware has them**, not from the kernel's memory. `oneli-speaker.ko` gives them only once the six clocks are on, SoundWire's only while it is awake and clocked.
- **Hardware version**, power state of every audio part (DAPM), clocks, pins, amplifiers, position of the stream.

### Leads checked at the source

| Lead | Result |
|---|---|
| Clock numbers and rates | the same as stock: 0x314 for the loudspeaker part, 0x30C for the frame clock, 19.2 MHz [SOURCE] |
| `wsa_mclk_mode_muxsel` | stock switches it only for the older clock 0x309, not for 0x314 [SOURCE]. Not touched |
| Register layout | stock's files say version 2.5 (`qcom,lpass-cdc-version = <6>`), the driver has a layout for it and picks it by reading the version. The simulation had 2.0, now 2.5. The run prints the real one |
| Two defaults | for `FS_UNGATE2` (0x0DC) mainline assumes 0x1F, stock 0x03. The driver never writes it. The run prints the real value |
| Frame counter | **a real difference:** stock clears it (bit 1 of 0x004) each time the loudspeaker part is switched on, mainline does not. Way `clear` |
| Joining the graphs | whole in the simulation, from the memory to the loudspeaker part. The old simulation never looked at it |
| Channel mask, frame clock | nothing found |

**Levels:** amplifiers at their lowest gain, -3 dB, compander, boost and current sensing off. Before any sound the player checks that `PA Volume` ends at 17 and `Digital Volume` at 81 for every amplifier in use, and that one step more is refused. **There is no speaker protection**, only short tones and low levels. The temperature is a note.

**After PASS:** which way it was decides what the permanent setup needs. **Without sound:** the diagnosis tells where it stops: a refused buffer, graphs not joined, a stopped frame counter, or a macro that waits.

## Tests

- `simulation/run`, real modules, pin and macro driver, topology and recorder in QEMU (IOMMU, lock checking). The simulated hardware reports every register access without a clock, and an input gives sound only with supply, clock, pins and selection right. 12 cases, among them each of the four clocks refused. **Four deliberate mistakes are noticed:** routes missing, stock's 2.96 V, pins of one pair forgotten, wrong PMIC.
- `KERNEL=folder test-mic`: 68 stand-in phones, phone side run for real.
- `test-parts DTC`: 8 damaged device trees refused, 10 checks of `stock-audio` with made-up vendor partitions.
- `make-parts` accepts the oneli tree of the base with audio/0002. in3's own tree is only on cat5, checked there by the script.

- **Loudspeakers, `speaker/simulation/run`:** the real SoundWire, amplifier, macro and both pin drivers in QEMU, with player and state program. 19 cases: both amplifiers, one dead, each prepared way being the only one that helps, none, every buffer refused, each clock refused. Four deliberate mistakes are noticed. **The simulated ADSP takes sound by our rules, it does not explain the hang.**
- `speaker/test-speaker`: 92 stand-in phones, a reset at each of the 21 steps, and seven copies with one check removed, all noticed. `speaker/test-make`: damaged device trees. `own-sound/test-pairs`: made-up recordings.

**Not covered:** the real SoundWire bus and amplifier, how loud -40 dB is on this phone, whether the top amplifier answers, in3's own tree and configuration (only on cat5, checked there by the script before anything is switched on).

## Next

1. Astra: review of `speaker/`, then `released-speaker` beginning with `3 runs`. No run before that.
