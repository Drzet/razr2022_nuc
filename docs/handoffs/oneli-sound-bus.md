# Loudspeakers silent: the bus must not go to sleep

Task "Audio agent" of `29a1618`, with the finding of 17:32. Branch `claude/sound-bus`, on `astra/margay2`. Offline work, nothing of it has run on the phone.

## Cause

**After 3 s without sound the driver puts the loudspeakers' bus into "clock stop". When it wakes, both amplifiers are lost.** [INFERRED for our phone, REPORTED for the same parts]

- [The ASUS Zenfone 9](https://github.com/denialwm/linux-perpetua/pull/168) has the same chip, the same two amplifiers on the same bus and the same supply. There both drop off with a bus clash when the bus leaves clock stop. With two patches its loudspeakers work, also after sleep. Merged there on 17 December.
- It fits all our readings: attached after loading, gone as soon as something plays, gone after 100 s without a sound (opening the card wakes the bus too), collision messages. It is not loading at boot.
- **0x22 is no answer.** An ignored command is not reported: the controller goes on, its interrupt for this (bit 19) is outside the driver's mask, and the read returns a byte marked as good [SOURCE]. So the readings of 17:03 say only "nobody listens".
- **Not explained:** why the tones in start 1 were heard at all, after a pause of 10 s, and why they were "very quiet".

**Compared with Motorola's files, no difference that explains it** [SOURCE]: controller 1.7 path, clocks, pins, slew rate, port table, frame shape, supply. "din-ports 2 against 3" is harmless, the driver uses our number, the table has 8 entries. Motorola also uses clock stop here, but waits until the link is off before it takes the clock away. Mainline does not wait. Perhaps that is the real fault, nobody has tested it.

## The repair, for the next kernel

`source optional/sound/add-bus.sh` after `margay2/options.sh`: three patches, 99 become 102, no new setting or module. `margay2`'s recipe is untouched.

| Patch | What |
|---|---|
| `0005`, ASUS | Bus with `qcom,no-clock-stop`: started anew on waking instead of clock stop. Two neighbouring lines adapted to our base |
| `0006`, ASUS, unchanged | Amplifier set up again after that. In our simulation it also works without it. It is in because the ASUS was tested with it |
| `0007`, own | The property at our bus, one line |

`check-recipe` of the next kernel has to expect one new property at `/soc@0/soundwire@3250000`.

## Proof on the installed `margay2`, without a build

One restart, about 3 minutes, tones at -20 dB with ceiling 74. **For Astra to release.** On cat5:

1. `tools/native-shell/optional/sound/try-sound awake on`. One line in `modprobe.d`: the bus never sleeps, from the next start on.
2. Restart the phone, log in.
3. `tools/native-shell/optional/sound/try-sound check`

- **Chip IDs right and tones heard:** cause proven. Build with `add-bus.sh`, then `try-sound awake off`. Until then the switch may stay as a makeshift, it costs some power.
- **Chip IDs wrong:** no tone is played, the script says so. Then this is not the cause, and the build is saved.

## The check now

- `try-sound first` and `check` read the **chip ID from both amplifiers before any sound**, twice: at once and after the bus has slept. It has to end in 02 02 (Motorola's and mainline's tables). Otherwise no tone. Once more after the tones.
- Only the four ID registers are read. The whole register file is about 13,000 reads on the bus.
- No tone while the ceiling is above 74.

## DisplayPort offered without a monitor

**That is how PipeWire works** [SOURCE, 1.4.2]: it creates an output for every device of the profile. The jack only marks it as not available, it does not remove it. Our profile names the jack as mainline's profiles do. `state` now prints whether a monitor is on the cable and what the desktop believes. If the two disagree, there is a fault, and the line says so. That reading is still missing.

## Checked

- **Simulation shows the phone's fault** with `margay2`'s device tree: attached, collision, 22 22 22 22, unattached on playing, music running, silence. With the repair, and separately with `awake`: right chip IDs and tones after every sleep.
- All 22 cases pass, 20 old and 2 new. Without `0005` the fault is back.
- `test-sound`: 39 stand-in phones, 7 copies with a check removed, all noticed.
- 102 patches apply, bus driver, amplifier driver and device tree compile without a warning from them, `check-shared` passes. No full kernel built.
