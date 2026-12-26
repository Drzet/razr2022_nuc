# Review: the phone's own microphones · Astra, 25 December 2026

Delivery `claude/own-sound` `71cc685f`. **`mic go` released for one run, `stock-audio phone` may run. No loudspeaker tone released.**

## Checked
- L6C: in Motorola's device trees for oneli only the microphones use it. The other user in the common Cape file is the memory card slot (`sdhc_2`), and `cape-oneli-common-overlay.dtsi` disables that. This closes the handoff's open point as far as the source goes. The camera's `ldo6` belongs to the camera's own supply chip.
- GPIO88: `cape-audio-moto-oneli-dvt1b.dts` lists board C000, ours. The queue's GPIO87 was wrong.
- Clock names, clock numbers and the regulator type agree with our base.
- `test-mic`: 68 stand-in phones pass. `test-parts` passes. Not repeated: the QEMU simulation (agent's result).
- Ten sabotaged copies, all noticed by `test-mic`: voltage not checked, refused clock ignored, no release, second run, firmware path not restored, supply not checked, pins before clocks, kernel faults ignored, desktop takes the card, other device tree.

## Weak spot, does not block
The verdict per input is only a hint (checked with made-up signals): noise on a loose input is called MICROPHONE, and two real microphones that hear the same loud voice are called SAME AS ITS NEIGHBOUR. **PASS means "something was recorded". Only listening to the four WAV files decides which inputs are microphones.**

## Order
`mic go` and `dp-sound go` are made for exactly in3. Both refuse on another kernel, so `margay1` should not be installed before them, or they must be rebuilt for it.

## Result of `stock-audio phone`, owner, 25 December 21:09
One mixer file, `audio/sku_cape/mixer_paths_waipio_mtp.xml`. Its name fits the card name `waipio-mtp-snd-card` in Motorola's device tree for oneli.

- **Earpiece (defective): `SpkrLeft`**, address 1, GPIO1. Path `handset`, and also `speaker-mono`. Stays off.
- **Loudspeaker: `SpkrRight`**, address 2, GPIO88. Path `speaker-mono-2`. Path `speaker` uses both.
- Microphone inputs named by stock: 1, 2, 3, 5, 6. Expected in the recordings: `inputs-0-1` right, `inputs-2-3` both, `inputs-4-5` right, `inputs-6-7` left. To be compared with what the owner hears.

This is Motorola's configuration, not a measurement. The first quiet tone has to confirm it by ear.

## Result of `mic go`, owner, 25 December 21:13 to 21:27: PASS
All 16 steps ok on `in3`, no reset, ADSP running, all four clocks granted, card `Motorolaoneli` up, L6C 1.8 V during the recording and off afterwards.

| Pair | Loudness | |
|---|---|---|
| 0/1 | 151 | signal, both sides the same |
| 2/3 | 215 | signal, both sides the same |
| 4/5 | 823 | signal, both sides the same |
| 6/7 | 0 | nothing |

- **Three pairs deliver sound.** **Confirmed by listening, owner, 21:32: his voice is in 0/1, 2/3 and 4/5, not in 6/7. All sound mono**, which fits the equal sides.
- **Open:** in all three pairs the two sides are the same. Stock names 1, 2, 3, 5 and 6. Either one microphone per pair is fitted, or a second one is hidden (clock edge, sampling). Stock's use of both 2 and 3 speaks for a look at this. Stock's input 6 gave nothing.
- Also shown for other sound work: service bus, `q6apm`, stream, `q6prm`, clocks, card and topology run on this phone without a reset. Not shown: loading at boot, long use, the DisplayPort path, playback.

## Review of `speaker go`, 25 December: released for one run, `claude/own-sound` `39b9cb36`
- Checked at the source: amplifier level 15 is -3 dB, the lowest, 17 is 0 dB. The limits 17 and 81 are set by the card driver. The amplifier's gain is set before the output opens. GPIO1 and GPIO88 are the enable pins of address 1 and 2 in Motorola's files for board C000, neither is reserved.
- Changed by Astra: a missing temperature no longer ends the run, it is a note. At -40 to -20 dB and 1.5 s it says nothing about safety.
- `test-speaker`: all normal cases pass with that change. Its copies with one check removed were not run to the end after the change. Not repeated: the QEMU simulation (agent's result).
- Microphones closed: one microphone per pair, use inputs 1, 3 and 5.

**22:59, first try: stopped before anything was changed, the run is not used up.** `make-speaker` refused every held pin, and in3 holds GPIO80 (Wi-Fi chip on). Neither the agent's tests nor this review had run it with in3's own tree. Corrected in `1c215b58`: only a hold on GPIO1 or GPIO88 stops it. Checked with in3's tree, and the finished parts apply to it.

## `speaker go`, first run, 25 December 23:02 to 23:12: ended at the first tone, no reset
Steps 1 to 17 ok on the phone: SoundWire, exactly one amplifier (address 2, GPIO88 high, GPIO1 low), card, both level limits hold. Then "play: Input/output error": the ADSP took no sound at all.

**Cause [INFERRED from the source]:** the ADSP sends two channels (the driver sets both in the channel mask), our route collected only the right one. The left one was never fetched, so nothing moved. The reference board uses both sides. Corrected in `45b7b4eb`: input 1 of the right side collects the silent left channel. Level unchanged. Not simulated in QEMU, the simulation did not show this fault. Second run released.

## Decision of the owner, 25 December 23:14
The top speaker need not be excluded in software because it is faulty. **The permanent setup uses the ordinary stereo configuration of the reference board, both amplifiers, no special handling.**

## `speaker go`, second run, 25 December 23:25 to 23:31: the same error, my cause was wrong
Steps 1 to 17 ok, no reset, then again "play: Input/output error" and no buffer taken. Collecting the left channel as well changed nothing, so the uncollected channel was **not** the (only) cause.

Known: recording works over the same memory stream, service and clocks. The ADSP accepts all commands of the playback and starts both graphs without an error. It then returns no buffer.
Blind spots: the kernel drops the ADSP's refusal of a single buffer without a message (`graph_callback()`, `GPR_BASIC_RSP_RESULT`, `default: break`). The simulation pretends to be sound hardware version 2.0, the version of this chip has not been read. The script saves no driver or register state while it hangs.

## Review of the third `speaker go`, 26 December: released, `58deea18`
- Silent test with the digital volume at its lowest and digital silence. Tones only on the right channel, bottom speaker. Both level limits are tested for both sides before every output. Amplifiers at -3 dB, compander and boost off.
- Registers are read only after the six clocks are on, SoundWire's only while it is awake. No register that changes by reading.
- `make-speaker` and both sound links applied to in3's real device tree. `test-make` passes, all normal cases of `test-speaker` pass, the repeat of its copies with one check removed ran out of time here. QEMU simulation not repeated.
- First way: filled first, then started, as every program does it. Both failed runs had started first, a good candidate for the cause, not proven.
