# Next desktop kernel in3 · 25 December 2026

**Written and tested off the phone, with the three audio additions of the queue `e55986a1`. One build and one RAM start are released.** `boot_a` only after Astra's look: she puts the SHA-256 of the image into `in3/released-boot_a`.

in3 = the installed in2 (`b1cab736`), unchanged, plus `g01` and `g02` from `claude/gmu` against the lost answers of the graphics chip's power controller. Plus, for the first sound over DisplayPort and byte for byte from `claude/adsp-probe` `a617c00d`: `audio/0001` (two prompts in Kconfig), `CONFIG_SND_SOC_TOPOLOGY=y CONFIG_SND_SOC_COMPRESS=y`, and `audio/0002` (the sound card node). 72 patches. **No audio driver.** Everything in `tools/native-shell/optional/in3`, the patches in `optional/gmu` and `optional/audio`, g01 and g02 byte for byte as in `a6cbad15` (the queue writes `a6cbad14`, that commit does not exist).

| Command on cat5 | Does |
|---|---|
| `build-in3` | copies in2's kernel folder on cat5 (no download), builds in `~/oneli/in3`, checks the finished image against the installed in2 |
| `try-in3 start` | the one RAM start with all checks, then back to in2 after Enter. A second `start` is refused, `checks` can be repeated while in3 runs |
| `try-in3 back` | in2, modules of in3 off the phone |
| `install-in3 check, go, finish, back, status` | `go` refuses without the release. `back` gives in2 from any state. Clock, rotation and fold program stay |

## Checks

- `check-recipe source`: the recipe of in2 as a whole by its known digest `89efb0d7…`, then the four patches by content and order, then name and the two settings. Never says PASS. Recipe of in3: `239be33031e2c1a54740d672e85bc9999ad65433abf4c1ca133975837f88114d`.
- `check-recipe build IN2.img NEW.img`: only this says PASS. Start files as in in2, and exactly these differences:
  - Settings: the name, `SND_SOC_TOPOLOGY=y`, `SND_SOC_COMPRESS=y`, and `SND_COMPRESS_OFFLOAD=m`, which the second one switches on. Compared here with Kconfig on the 72 patches: no other line changes. My base lacks the producer's settings (only on cat5), the check on cat5 uses the real images.
  - Device tree: only the `sound` node. `compatible` and `model` on it, one link with `cpu` (q6apmbedai, port 104), `codec` (the DP controller) and `platform` (q6apm), resolved to the nodes that they point to. The new node shifts the numbering of the tree, so numbers may differ only where both point to the same node.
- `build-in3` stops if one of these is in the module set: `apr`, `snd-q6apm`, `q6apm-*`, `q6prm*`, `snd-q6dsp-common`, `snd-soc-sc8280xp`, `soundwire-qcom`. Against in2 only `snd-compress` may be new.
- Compiled here with clang 18: `sound/` with the two settings, `a6xx_gmu.c` with g01 and g02, the device tree. No warnings. The full build with cat5's gcc is the build itself.
- The graphics driver is a module, so the image cannot show it. `build-in3` checks its source file in the kernel folder: `a6xx_gmu.c` must be git blob `dcc9b589…`, computed here from base, `0011`, `g01`, `g02`.
- `test-recipe`: 40 wrong versions refused, among them new ones for each addition, 3 right ones pass. `test-trial`: build, session and installer against a stand-in phone, 79 cases. `test-session`: 19 cases with the real `oneli-gpu`.

## RAM start, three steps

0. **Sound core, by itself:** `snd_soc_core` loads with `snd_compress` and without a kernel message about an error, no audio driver is loaded, the sound cards are those that in2 showed before the restart.
1. **Screens:** login, close, open, unlock. The fold program's own log must show both ways.
2. **Graphics, one minute, hands off:** a small message on the screen every 2.5 s wakes the chip, `oneli-gpu --watch` counts. **Pass:** `hfi` does not rise, no new graphics message, no lost answer since the start, and the chip went on at least 20 times. With fewer it says that this proves nothing. The count of in2 is noted before the restart for comparison.

Cameras, touch panels and decoder are not in the RAM start (nothing about them changes). `install-in3 finish` checks them.

## Tools that ask for the kernel's name

| Tool | Now |
|---|---|
| `tools/fold` | in2, in3 |
| `rotation-install`, `rotation-button` | in1, in2, in3. Before, they refused in2 as well |
| `adsp-probe` (`claude/adsp-probe` `210c97f`) | **in1 and in2 only.** Not mine, and it runs before in3 exists. It takes image, modules and kernel folder from `in2/common.sh`, so a run on in3 would need a third entry there |

## Not checked

The build, the phone, whether the messages on the screen really let the chip sleep between them.

## RAM start, 25 December, about 19:00: NOT passed

- Built on cat5, started once from RAM. in3 ran and answered over USB, the sound step passed (sound core loaded, same cards, no audio driver).
- **The inner screen stayed dark (owner). in3 itself did not fail:** kernel, sensors, login window and USB ran for 67 s, no graphics or display error in the log, the clock and the sound core worked.
- **The power-off came from the login window** [VERIFIED: `sddm: Message received from greeter: PowerOff` at 51.6 s, then an orderly shutdown and a start by the charger]. [INFERRED] A finger on the dark glass met its power-off button, 4 s after a short press of the power key.
- **Why it was dark is not known.** `inner panel start 1: status 0x9c at attempt 1`, so the panel said awake and on at once. The next start of in2 needed its second attempt (0x0c, then 0x9c) and had a picture. The old fault of the first start, black with 0x0c, looks different in the log. Not excluded: the panel's brightness left at 0 (its start table ends with 0 and waits for the backlight), or no picture stream. **Nothing points at g01, g02 or the audio additions, and nothing excludes them.** The panel driver, its settings and the device tree outside the sound node are those of in2.
- Fold, graphics (`hfi`) and login are therefore not tested. in2 runs again, modules of in3 are off the phone, `boot_a` was never written.

**For a second start, written and tested off the phone (scripts only, same image `8ae30eaf…`, same recipe):** `try-in3` first asks whether a picture is there and warns not to touch a dark screen. If it is dark, it saves the display state (backlight, DRM, clocks), sets the brightness anew and asks again, then switches the screen off and on and asks again. So one start tells which of the two it is. A picture that needed help is said in the result. `test-trial`: 79 cases. **A second start is refused until `in3/released-starts` says 2: Astra's decision.**

## Second RAM start, 25 December, about 19:16 to 19:23: accepted by Astra, released for `boot_a`

- Picture at once (`status 0x9c at attempt 2`), sound core, fold program both ways (opening with the first request, 1.0 s), login, touch and rotation as usual (owner).
- Graphics: **0 late interrupts and 0 lost answers in 4 minutes, in2 had 88 late interrupts in the 14 minutes before.** The script said FAIL only because it counted 17 wake-ups instead of 20. The limit was a guess and was not reached. It stays as it is, the measured difference decides.
- `install-in3` now takes this review (`ram-start-accepted` in `released-boot_a`). The file names the image by its first 8 digits, the full hash is only on cat5. `test-trial`: 85 cases.
