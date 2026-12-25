# The phone's own microphones, then its loudspeaker

Queue `fa52c04a`, item 6. Branch `claude/own-sound`, on `claude/dp-sound` and `claude/inner-touch` `c316acef`. Files: `tools/native-shell/optional/own-sound/`.

**State, 25 December: microphones written and tested offline, loudspeaker planned, its level limit tested. Nothing was run on the phone, nothing was built on cat5.** `mic go` refuses until Astra adds the file `released-mic` (any text) next to it.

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

## Loudspeaker: plan, not written as a run

Waits for `stock-audio` and for clocks and card proven by the microphones.

1. **Earpiece amplifier off in hardware:** its node is not added and its enable pin is held low. Address 1 (`SpkrLeft`) is GPIO1, address 2 (`SpkrRight`) is GPIO88.
2. Steps 1 to 10 as above, with the two WSA clocks added to the clock check. Then WSA pins, WSA macro, SoundWire with a check that exactly one amplifier answers, the amplifier, the card, and last one tone at a tenth of full scale, lowest level first.
3. The name `SpkrLeft` or `SpkrRight` stays. **Limit tested** with the real controls of macro and amplifier: both `PA Volume` end at 17 (0 dB), both `WSA_RX Digital Volume` at 81 (-3 dB), one step more is refused, a higher level left over from before is pulled down. With another name the limit is gone [CHECKED in QEMU]. It is a limit, not speaker protection.

## Tests

- `simulation/run`, real modules, pin and macro driver, topology and recorder in QEMU (IOMMU, lock checking). The simulated hardware reports every register access without a clock, and an input gives sound only with supply, clock, pins and selection right. 12 cases, among them each of the four clocks refused. **Four deliberate mistakes are noticed:** routes missing, stock's 2.96 V, pins of one pair forgotten, wrong PMIC.
- `KERNEL=folder test-mic`: 68 stand-in phones, phone side run for real.
- `test-parts DTC`: 8 damaged device trees refused, 10 checks of `stock-audio` with made-up vendor partitions.
- `make-parts` accepts the oneli tree of the base with audio/0002. in3's own tree is only on cat5, checked there by the script.

**Not covered:** the real ADSP's answers, the real microphones, whether something else on the chip uses L6C.

## Next

Release or changes by Astra: first `stock-audio phone` (reading only), then `mic go`. Independent of the DisplayPort run, in any order.
