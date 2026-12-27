# margay2: loudspeakers silent in start 2 · 26 December 2026, 17:03 to 17:16

Audio drivers loaded at boot, Debian held back 20 s, image `3492aa87`. **Nothing heard at all**, music at 98 % of the desktop's slider, ceiling 74, 77, 80, 81, mono on and off. In start 1 (drivers loaded by hand, mono off) tones at -30, -20 and -10 dB were heard, all "very quiet".

**In order, read while the music played:**
- Desktop's output is Loudspeakers. `pcm0p` RUNNING, position moves.
- Every widget of the path is on, up to `SpkrLeft SPKR` and `SpkrRight SPKR`.
- `DAC Switch` on, `PA Volume` 15, `COMP Switch` off, `Digital Volume` 81, on both sides.

**Not in order:**
- **Every register that has to come from the amplifier itself reads 0x22, on both amplifiers**: chip ID 0x3401 to 0x3404, `PA_FSM_STA` 0x3413, `PA_FSM_ERR_COND` 0x3414, temperature 0x3422 and 0x3423, `INTR_STATUS` 0x3483 and 0x3484, and addresses that do not exist (0x340c to 0x340f). The plausible values beside them come from the driver's copy.
- `qcom_swrm_irq_handler: SWR bus clsh detected` at 354.2 s and 477.7 s. The driver then switches this message off until the next resume. Not among the faults that start 1 reported.
- At loading: `din-ports (2) mismatch with controller (3)`, `wsa_macro: using zero-initialized flat cache`.

**Meaning [INFERRED]:** the SoundWire connection does not carry reads, and then probably not writes either. The amplifiers may run with whatever they had, or not at all. That would also explain "very quiet" in the earlier runs, whose level did not follow the settings as expected.

**Not known:** whether these reads ever worked on this phone. Start 1 and the runs of 26 December only checked "Attached". Whether loading at boot, the 20 s, or a suspend and resume of the bus makes the difference.

## Correction from the run's output, 17:21

- **Start 2: both amplifiers were `UNATTACHED` 100 s after the start**, before any sound and before the first collision (354 s). Start 1, drivers loaded by hand and looked at right afterwards: both `Attached`, tones heard.
- So the register readings above come from amplifiers that were not on the bus. They do not show that the connection was bad in the earlier runs, and "very quiet" stays unexplained.
- Two explanations fit, not told apart: they never come up when the drivers load at boot, or they are lost when the bus goes to sleep and wakes again.
- Microphone recorded in both starts, mean level 122 and 712.

## Installed from flash, 17:27

The installer ended with "margay2 is installed and checked", without its addition "The loudspeakers stay silent for now". It leaves that out only if card, **both amplifiers `Attached`** and desktop devices are there. So they do come up at boot, at least in this start. That speaks for the second explanation, lost when the bus sleeps and wakes, or for chance. [INFERRED]

## Agent's answer, reviewed by the coordinator · 18:10

`claude/sound-bus` `7e33bac`, [handoff](https://github.com/Drzet/razr2022_nuc/blob/7e33bac9b4a525954f806671f64b4f9c3047312e/docs/handoffs/oneli-sound-bus.md). Cause: after 3 s without sound the bus goes into clock stop, and the amplifiers do not come back from it. The same parts do this on the ASUS Zenfone 9.

- **Read in the source:** the bus driver sleeps after 3000 ms and takes the clock stop path. The chip ID registers are volatile, so the new check reads the amplifiers and not the driver's copy. No tone without the right ID, none with a ceiling above 74.
- `test-sound` run once: as expected, 39 phones. Patches 0005 to 0007 apply to `margay2`. `margay2`'s recipe is unchanged. Not repeated: the simulation.
- **RELEASED: the proof without a build**, `try-sound awake on`, restart, `try-sound check`, from `astra/margay2` `149afd923bcdec446ca8647078d41f5926953011`.
- **Not released:** the three patches. They wait for the proof.

## Seen as it happens, 18:12 to 18:18 · plain `margay2`, in the dock, `awake` not set

The owner started an MP3 in VLC: about a minute of silence, then the loudspeakers played. DisplayPort played as well, a monitor was connected. At 18:13 both amplifiers were `Attached`, no collision in this start's kernel log. Then status of bus and amplifiers read five times a second while he paused and played:

| Time | Bus | Amplifiers |
|---|---|---|
| 18:14:12 | active, music playing | both `Attached` |
| 18:16:47 | suspended | both `Attached` |
| **18:16:54** | **active again** | **both `UNATTACHED`** |
| 18:17:17 to 18:17:52 | suspended and active twice more | both stay `UNATTACHED` |

- **The loss comes with the bus waking up**, one sleep was enough. That is the agent's cause, now seen on our phone and not only inferred. That keeping the bus awake cures it is still to be shown.
- **Not explained:** they had been lost at 17:32 and were back by 18:13 without a restart. So the loss is not always permanent, and one good run alone would prove little. The comparison with this table does.

## Proof with the bus kept awake · 18:24 to 18:29 · `RESULT: PASS loaded at boot`

`try-sound awake on`, restart, `try-sound check`. Bus `now: on`, both amplifiers `Attached` 108 s after the start.

- **Both amplifiers answer with the right chip ID**, before and after the tones. The line "after the bus has slept" does not apply here, the bus was kept awake.
- Tones at -20 dB, ceiling 74: the higher one heard, clean. The low one not, the top loudspeaker is defective.
- **Music at a normal, clearly audible level** at ceiling 74, no louder step needed. Microphone 5.2 s, mean level 326. No fault in the kernel log.
- **Still open:** music after two pauses of 20 s, the case that failed at 18:16 without the switch.
- Small: after Enter the script says nothing while it records and then waits, and looked stuck to the owner.

## After the pauses · 18:31

Owner: MP3 and YouTube play after the pauses, "but very quietly, even VLC at 120 % is not loud".

- **Cause and cure shown:** without the switch one pause lost both amplifiers, with it they stay. **Decision: `sound/0005` to `0007` go into the next kernel**, with the inner screen's table 3. Until then `awake on` stays set.
- **Next, on its own: loudness.** Ceiling 74 is -13 dB. Steps 77, 80, 81 within the limit released before, each only if clean.

## Loudness · 18:36

Ceiling set to 81, the most the card driver allows (-6 dB with the amplifiers). Owner, quiet room, VLC at 120 %: "ok-ish, but still too quiet", compared with VLC on his Razr 50 Ultra. No distortion reported. Stock Android on this phone was not compared.

Read in our source: amplifier gain (`PA Volume`) 15, the card driver allows 17, 3 dB more. Compander and boost off. No speaker protection. One of two loudspeakers is defective.

## Louder: agent's answer, reviewed by the coordinator · 22:45

`claude/loudness` `0f0ec26`, [handoff](https://github.com/Drzet/razr2022_nuc/blob/0f0ec26aca2afa20b768980f21094052e3cb07f2/docs/handoffs/oneli-loudness.md). Mono, high-pass, compressor and limiter in front of the loudspeaker output only. As a second step `PA Volume` 17 in place of 15, 3 dB, the card driver's limit.

- **Corrected by the coordinator:** `try-sound` accepted only `margay2`, now `margay3`.
- **Read in the source:** the amplifier's start values do not touch the gain, and the driver writes the gain back at every waking. So it stays what was set, also with `sound/0006`.
- `test-sound` as expected, 55 stand-in phones. Not repeated: his loudness figures and the simulation.
- **Risk:** 3 dB more without speaker protection. Only behind the limiter, and only after the owner found step 2 clean.
- **RELEASED: `try-sound louder`**, `astra/louder` `1424e8922922eb6bed0c5e01533ad84fbd93e762`. Way back `try-sound louder off`. No kernel, no restart.

## Louder: result · 22:45, on `margay3`

Owner compared with his own music: 2 clean, **3 kept** (compressor and limiter, gain 17, ceiling 81), clean at the loudest place. He would like more, and decided to **leave it as it is**. Louder needs speaker protection: idea for later, first step would be the loudspeaker's data in the stock files. The limits of 81 and 17 stay.

- **Open, small:** the script ended with `FAIL, faults` for one line, `SWR bus clsh detected` at 1080 s of this start. The music went on. Not looked into: whether it comes with every waking of the bus. The new path no longer hides this message while the bus goes to sleep and wakes [INFERRED].
