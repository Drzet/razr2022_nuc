# The phone's own microphones, then its loudspeaker

Queue `fa52c04a`, then `ca8c35db`, item 6. Branch `claude/own-sound`, on `claude/dp-sound` and `claude/inner-touch` `c316acef`. Files: `tools/native-shell/optional/own-sound/` and `speaker/` next to it.

**State, 25 December: `mic go` passed at 21:27, all 16 steps, no reset. The run for the bottom loudspeaker is written and tested offline, not released, not run.** `speaker go` refuses until Astra adds the file `released-speaker` (any text) next to it.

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

## Bottom loudspeaker: `speaker go`

Phone on cat5 USB, no dock, on in3. About 15 minutes, one restart at the end. No kernel build. If `margay1` is installed first, the script refuses and the run has to be rebuilt for it.

`SpkrRight` = address 2 = GPIO88 as the bottom one comes from stock's configuration, not from a measurement. The first tone, by ear, confirms it.

| Step | |
|---|---|
| 1 to 8 | as in `mic go` |
| 9 | parts. **GPIO1 held low from here to the restart**, checked in the pin controller |
| 10 | six clocks (the four known ones and the two of the loudspeaker part), each answer checked |
| 11, 12 | pins, VA macro: it gives the frame clock |
| 13 | WSA macro |
| 14 | SoundWire (`soundwire-qcom` from the base, missing in in3) and the amplifier, silent. **Exactly one amplifier may answer, and it must be address 2** |
| 15 to 17 | card, topology `speaker-tplg.bin`, DisplayPort link off |
| 18 to 20 | up to three tones, 1 kHz, 1.5 s, each with a yes of its own |

**Before every tone:** GPIO1 is an output and low, one amplifier answers, its address is 2. The player then checks on the card itself that `PA Volume` ends at 17 and `WSA_RX1 Digital Volume` at 81, that the kernel refuses one step more, and that there is no `SpkrLeft`. Otherwise no tone.

**Levels:** -40, -30, -20 dB of digital full scale. The amplifier stays at its lowest gain, -3 dB, with compander, boost and current sensing off, so nothing else raises the level. Only the right channel carries sound.

**Ends at once** when the owner hears a clean tone from the bottom (PASS), hears it from the top, hears distortion, does not type yes, or on any fault.

**About that temperature:** the driver calculates it with fixed calibration values, not those of the chip, so it is rough. It gives none before the first tone and none outside 5 to 44. It is shown after each tone as a note and decides nothing (Astra, 25 December: at these levels it says nothing about safety, and a missing value would waste the run). It is the amplifier, not the voice coil: **there is no speaker protection**, only short tones and low levels.

### Found by the simulation, corrected

1. The clocks were looked up by a name that never matches. It would have ended the run at step 10, without harm.
2. **The audio pin controller has a `gpio1` too.** A plain search in the kernel's list can read that one, and the earpiece check would have looked at the wrong pin. It now reads only the phone's own controller, and a test covers it.
3. Without `qcom,port-mapping` a single amplifier gets the ports of the left side, and the sound goes nowhere.

## Tests

- `simulation/run`, real modules, pin and macro driver, topology and recorder in QEMU (IOMMU, lock checking). The simulated hardware reports every register access without a clock, and an input gives sound only with supply, clock, pins and selection right. 12 cases, among them each of the four clocks refused. **Four deliberate mistakes are noticed:** routes missing, stock's 2.96 V, pins of one pair forgotten, wrong PMIC.
- `KERNEL=folder test-mic`: 68 stand-in phones, phone side run for real.
- `test-parts DTC`: 8 damaged device trees refused, 10 checks of `stock-audio` with made-up vendor partitions.
- `make-parts` accepts the oneli tree of the base with audio/0002. in3's own tree is only on cat5, checked there by the script.

- **Loudspeaker, `speaker/simulation/run`:** the real SoundWire, amplifier, macro and both pin drivers in QEMU, with two simulated amplifiers that answer only while their enable pin is high. 11 cases. In the good ones GPIO1 goes low, and all three tones arrive only on the right channel, only on port 4, at the intended level and lowest gain. Seven deliberate mistakes are noticed, among them pin not held, wrong address, wrong enable pin, name without a limit.
- `speaker/test-speaker`: 86 stand-in phones, a reset at each of the 20 steps, and six copies with one check removed, all noticed. `speaker/test-make`: damaged device trees. `own-sound/test-pairs`: made-up recordings.

**Not covered:** the real SoundWire bus and amplifier, how loud -40 dB is on this phone, in3's own tree and configuration (only on cat5, checked there by the script before anything is switched on).

## Next

1. Astra: review of `speaker/`. No run before that.
