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
