# Louder loudspeaker

26 December 2026, audio agent. Task: "the loudspeaker is too quiet". Branch `claude/loudness`, on `astra/margay2` `149afd9`. **Nothing here has run on the phone.** No kernel change, no restart.

## One command

`tools/native-shell/optional/sound/try-sound louder` on cat5, phone on the cable, music playing on the phone.

- It fetches `swh-plugins` and `alsa-utils` from Debian (phone online), then switches while the music goes on: **1** as it was, **2** compressor and limiter, **3** the same and 3 dB more from the amplifiers. **k** keeps, **q** goes back.
- 3 is offered only after 2 was judged clean. Any end without **k** goes back to 1.
- **Way back at any time: `try-sound louder off`.** It removes everything. Only the two packages stay.

## The five points

1. **`PA Volume` 15 to 17.** 3 dB by Motorola's and mainline's tables, inside the driver's limit [SOURCE]. **Against it:** without protection, 3 dB more excursion and twice the power on the one good loudspeaker. **Not proven that it is audible:** on two WSA884x laptops this control changed nothing when measured (omarchy-pkgs PR 1842 and 3835). WSA884x is another chip, but listen for the step from 2 to 3. It is set only together with the limiter.
2. **Compressor and limiter**, only for the loudspeaker output: mono, high-pass 350 Hz at 24 dB per octave, compressor (-24 dB, 4:1, +14 dB), limiter -0.3 dB, hard stop. Numbers below.
   - It replaces `mono on`: the mix is made before the limiter. If that switch is on, nothing gets louder or quieter by it.
   - Its own program (`oneli-louder.service`). If it ends, the music goes on without it.
   - DisplayPort stays untouched. The desktop's slider works after the limiter.
3. **Stock** runs the compander, V/I sensing and protection in the ADSP (`speaker_protection_enabled`, `cps_enabled`), digital 0 dB [SOURCE, files of the sister phone Edge 30 Ultra]. Its gain goes up to 18 or 21 dB, held by the protection. That is most of the gap. Motorola's driver switches only the DAC, COMP and VISENSE ports of the amplifier, no boost port [SOURCE].
   - **Compander and boost stay off.** Upstream's profile switches both on for this chip, without protection. But mainline holds the gain at the register's value while playing, so no gain of stock's kind is to be expected [INFERRED].
   - **Protection in the ADSP: the driver part is in our kernel** (modules `0x070010E2` and `E3`, both enabled when present). **Missing:** the V/I return path in topology and device tree, and the loudspeaker's data. I found no topology in audioreach-topology that uses the modules. Qualcomm said in April that the rest is being tested. Without the loudspeaker's data I would not switch it on. A project of its own, not the next step.
4. **81 and 17 stay.** No proposal beyond them.
5. The command above.

## Numbers

Eight pieces of free music, 40 s each, against today's setting. "Louder" is K-weighted behind a stand-in for a small loudspeaker (12 dB per octave below 700 Hz, an assumption). [CHECKED, computed with the same plugins]

| Music | Louder by, mean (range) | Highest average level, before and after |
|---|---|---|
| dynamic | 8.0 dB (4.4 to 13.2) | -14.1, -10.7 dB |
| mastered loud, +4 dB | 5.0 dB (1.2 to 10.3) | -10.3, -9.9 dB |
| extremely loud, +8 dB | 1.9 dB (-1.6 to 7.3) | -7.0, -9.1 dB |
| speech at -12 dB | 13.3 dB | |

- **Peak never above -0.3 dB**, today 0 dB. The average stays below what the loudest music already sends today.
- **Excursion is not strictly lower:** up to 3.8 dB more than now for dynamic music, at most 0.4 dB for loud music. Estimated for a resonance of 500 to 900 Hz.
- **Honest limit: music that is already mastered loud gains little from 2.** For it, step 3 is the larger part.
- In PipeWire 1.4.2 and WirePlumber 0.5.8 themselves, x86: one piece from -23.2 to -14.7 dB average, peak -0.3 dB, also with the player at 120 %. Checked too: switching while playing, change to DisplayPort and back, loudspeaker appearing later, WirePlumber restarting, plugin missing, suspend when idle. About 0.3 % of one core on that machine.

## Compared with what others use

- `speaker-loudness-fix` (Debian 13, same PipeWire): same plugin, -20 dB, 4:1, +12 dB, reports about +10 dB. My first version (+16 dB, 3:1) drove the limiter over 3 dB for 5 to 23 % of the time. Now 2 to 5 %.
- `x1c13-smartaudio`: same way of attaching it to the loudspeaker output only.
- One project (IdeaPad Slim 5) reports that a smart filter can be bypassed silently. I could not read its page. Here the signal behind the filter was measured, and the phone script refuses if sound goes past it.
- Asahi adds `speakersafetyd`, a protection model outside the DSP. It needs V/I data and the loudspeaker's data, which we do not have.

## Not covered

How it sounds. The phone itself. That Debian's arm64 packages hold the files in the expected folders: the installer looks and stops if not. Whether KDE shows the filter as an extra output.

`test-sound`: all as expected, 55 stand-in phones, each new check also removed once. The QEMU run with the changed profile passes. The microphone step of `try-sound` now says when it records and when it checks.
