# Built-in sound for good, for `margay2`

Queue `e1229705`, part B. Branch `claude/sound`, on `claude/margay` (`margay1`) and `claude/own-sound`. Files: `tools/native-shell/optional/sound/`. **Offline only. Nothing here has run on the phone, and the owner has nothing to run before `margay2`.**

Delivered: loudspeakers, microphones 1, 3 and 5 and DisplayPort on one sound card, drivers loaded at boot, a desktop profile, mono as a local setting, a level.

## For agent A

`source optional/sound/add.sh` after `margay1/options.sh`. It adds nine patches (77 become 86) and four settings. `audio/0001` and `0002` stay as they are. Any order with other patches is fine, only `0004` touches the end of `sm8475-motorola-oneli.dts`.

| Patch | Why |
|---|---|
| `0031`, `0032`, `0033`, `0034` upstream text, `0035` | Loading at boot. The same five were in every module that ran on 25 and 26 December |
| `sound/0001` pm_clk, Abel Vesa, 2 November, on the list | A clock that the ADSP refuses becomes an error. Without it the pin driver touches registers without a clock, which resets the phone. [Reported](https://github.com/denialwm/linux-perpetua/pull/103) for stopping the ADSP with the card bound |
| `sound/0002` own | The 5 s block when buffers are filled before the start |
| `sound/0003` own | The position was one frame short. If the first buffer comes back late, ALSA sees a false underrun |
| `sound/0004` own | Device tree: both amplifiers, three microphones, two links. Values are those of the runs that passed |

`0036` is left out: it was in no module that ran, and it changes a driver that the battery uses.

**Settings:** `QCOM_APR=m SND_SOC_QDSP6=m SND_SOC_SC8280XP=m SOUNDWIRE_QCOM=m`. All four hold against margay1's configuration, nothing else in the image's settings changes. `clock_ops.c` is in the image, the rest is modules.

**19 new modules:** apr, soundwire-qcom, snd-soc-sc8280xp, snd-soc-qcom-common, snd-soc-qcom-sdw, snd-q6dsp-common, snd-q6apm, q6apm-dai, q6apm-lpass-dais, q6prm, q6prm-clocks, q6core, q6afe, q6afe-dai, q6afe-clocks, q6adm, q6asm, q6asm-dai, q6routing.

**To change in the copies for margay2:**
- `build-margay2`: 86 patches (plus yours). The two checks "audio drivers are in the module set" and "modules that in3 does not have" must expect exactly these 19.
- `check-recipe`: `0004` adds nodes and references, so the numbering in the device tree moves. "Everything else byte for byte" needs a comparison by path.
- `kernel-features`: `"sound": (("snd-soc-sc8280xp", "q6apm-dai", "q6apm-lpass-dais", "q6prm-clocks", "soundwire-qcom", "snd-soc-wsa883x", "snd-soc-lpass-wsa-macro", "snd-soc-lpass-va-macro"), ("qcom,sm8475-sndcard", "sdw10217020200"))`.
- `trim.config` keeps its lines, the settings above come after it. Its comment about resets is out of date.

**Memory votes: the sound does not complete `1700000.interconnect`** [checked in the compiled device tree and configuration]. None of its nodes has an `interconnects` entry, and none of the 19 drivers fits a node that waits there. Of the 8 devices that are on and need this interconnect, only `crypto@1dfa000` has no driver: `CONFIG_CRYPTO_DEV_QCE` is off. So that is very likely the part that keeps the start requests alive [INFERRED]. **Do not switch that option on in `margay2`.** `read-votes` in the RAM start stays necessary.

## On the phone

`try-sound` runs on cat5. It expects the name `7.3.0-rc6-margay2`.

1. **Before the RAM start:** `try-sound install`. Topology to `/lib/firmware/qcom/sm8475/`, profile to `/usr/share/alsa/ucm2/`, and a hold (`blacklist apr`): the next start loads no audio driver. On margay1 and in3 all of it is without effect. It refuses if an older line in `modprobe.d` blocks audio.
2. **First RAM start, desktop is up:** `try-sound first`. Loads the drivers on the running desktop, then loudspeakers in three steps, microphone, faults. If all is well the hold is released.
3. **Second RAM start:** `try-sound check`. **This is the first time audio loads at boot.** If the phone resets, the next start is the installed margay1 from `boot_a`, without audio drivers.
4. When a display with speakers is there: `try-sound dp`, with unplugging while playing. **It replaces `dp-sound go`.**

Two RAM starts instead of one: loading at boot was suspected of resets in December and has not been shown since. The hold keeps that apart from A's display changes.

## Level, to be decided by ear

| | Loudest possible, digital and amplifier together |
|---|---|
| Heard on 26 December, "very quiet" | -43 dB |
| **Proposed: `Digital Volume` 74, `PA Volume` 15** | **-13 dB**, 30 dB more |
| Limit of the card driver, 81 and 17 | -3 dB |

- This is a ceiling. The desktop's slider works below it, in software. **WirePlumber normally starts new outputs at 40 %, about 24 dB lower**, so judge it at 100 %.
- **Still too quiet at 81:** `try-sound louder`, see [oneli-loudness.md](oneli-loudness.md).
- `try-sound level N` moves it in steps of 1 dB, up to 81, without a build. If 74 is too quiet: 77, then 80. The value that the owner chooses goes into `HiFi.conf`.
- Compander and boost stay off, so the gain is fixed. **There is no speaker protection under Linux.** That is why I do not propose the limit itself.
- The profile sets the levels every time the loudspeakers are switched on, whatever a program changed before.

## Desktop profile

- **Loudspeakers**, stereo as on the reference board. **DisplayPort**, offered when a monitor is connected, and then preferred. **Microphones 1, 3, 5**, one at a time, on both channels. 5 comes first, it was the loudest on 25 December. They are numbered because their places are not known.
- **Mono, for the owner's phone only:** `try-sound mono on` creates `/etc/oneli/speaker-mono`. Both loudspeakers then play left and right together, each side 6 dB lower so that the sum cannot clip. Off as delivered, nothing in the kernel, nothing for the release notes.

## Checked

- **QEMU, `simulation/run`:** real drivers, real alsa-lib 1.2.14, our topology and profile, our device tree file itself; simulated ADSP, registers, amplifiers and display. 20 cases: drivers loaded all at once in eight different orders, three streams at the same time, unplugging, an underrun, buffers back before the start, mono, each of six clocks refused, one amplifier dead, the ADSP's audio part restarting while playing. All pass. The large case failed once with an underrun while the same computer was compiling, then passed three times out of three.
- **`simulation/without`:** leaves out `0001`, `0002`, `0003` in turn. Each time the fault comes back: register without its clock, 5 s timeout, false underrun.
- **`test-sound`:** 25 stand-in phones, and five copies with one check removed, all noticed.
- All 86 patches apply to `6ae44419`. Drivers and device tree compile without warnings (gcc 14). `check-shared` passes. No full kernel was built.
- **`dp-sound`:** the player fills first, then starts. Its modules now include `0002` and `0003`. Its simulation and 56 stand-in phones pass.

## Not shown, and limits

- Loading at boot, PipeWire and WirePlumber themselves, DisplayPort sound, unplugging while playing: only simulated, or not at all (PipeWire). `try-sound` finds the desktop's devices by the names PipeWire usually gives them, not checked on the phone. If they differ, it says so and prints what is there.
- **If the ADSP's audio part restarts while Linux runs, only DisplayPort comes back.** Loudspeakers and microphones give errors until the phone restarts. That is how mainline works. No reset in the simulation.
- **If one amplifier does not answer, neither plays**, also mainline.
- GPIO88 for the bottom amplifier is from Motorola's files for board C000. Another board revision may differ, which matters for a release.
- No echo cancelling, no equaliser, no calls.

## Next

Astra: review of the four patches in `sound/` and of the level. Then A takes `add.sh` into `margay2`.
