# Thin lines through text on the inner screen · for Astra's review · 26 December 2026

Branch `claude/inner-lines`, on `astra/margay2` `234ef04`. **Offline only: nothing ran on the phone or cat5.** No new kernel, not part of `margay2`.

**Result: our table 1 is most likely the one for other panels. The right one is Motorola's ordinary table, here called 3.** It differs from ours in ranges 9 to 14, the ones used when the buffer is nearly full, so where there is much small text. [INFERRED until the owner has seen it]

## One thing in the queue does not work

`dsc_table` cannot be used for the choice. It knows 0, 1 and 2, and table 3 is none of them. **In its place: a small helper module, loaded for two minutes and unloaded again.** It changes 15 numbers in memory, which the display driver reads for every picture. Unloading or a restart puts back what was there.

## Why table 3

| Where | What it says |
|---|---|
| Motorola's display code for our chip (LineageOS `android_kernel_motorola_sm8475-modules`, `sde_dsc_helper.c`, `dsi_panel.c`) | has both tables. Ours is used only if the panel's device tree has the flag `qcom,mdss-dsc-novateck-ic`, otherwise 3 |
| Motorola's display device trees, branches with that flag | set for NT37703, NT37705 and NT37707. **Never for NT37701A** (14 files in two branches) |
| Same, our panel's own file (`…csot-nt37701A-667-1080x2400-dsc-cmd-common_v2.dtsi`) | no flag |
| Port of the Moto G82 (CSOT NT37701, same size, slices, depth) | only the first maximum had to go from 4 to 8. That is table 3 |
| Huawei's driver for BOE NT37701A | the same values |

## What the model shows

`dsc-model` is my own encoder and decoder after the standard, not Qualcomm's or the panel's. With equal tables not one of 200 slices is wrong, on every picture tried. If the panel has table 3:

| Controller sends with | KDE-like window | Test page | Seen on the phone |
|---|---|---|---|
| 0 | 163 of 200 slices wrong | 200 | garbled, 24 December: fits |
| 1 (today) | 3, thin lines from the text to the right edge | 86 | the owner's photo: fits |
| 2 | 3 | 83 | "looked clean" on 24 December: fits, if nobody looked at small text |
| 4 | 2 | 42 | never tried |
| **3** | **0** | **0** | **to be seen** |

The model cannot tell 1, 3 and 4 apart as the panel's table from the photo alone: any two of them that differ give such lines. That choice rests on the sources, and the test decides it.

*Along the way:* the first version of the model had a fault of its own (rounding beyond the available bits at pure white and black). It showed only on the denser test page. Corrected, all numbers above are from after that, and the test now catches it.

## For you to do

Release: write `9586594762da788eaa73afd2b9654142cef3bb58d43a33728a46748f3e25b0e3` into `tools/native-shell/optional/inner-lines/released`. Any change to the files makes the number invalid.

## For the owner, after the release

Phone on cat5 USB, unfolded, logged in, `margay1` or `margay2`:

```
tools/native-shell/optional/inner-lines/inner-lines go
```

A page of small coloured text opens. Tap it once, then answer "lines?" for pictures A, B and C. About two minutes. Keep the screen on. Paste the output.

| Lines in A / B / C (tables 1 / 3 / 4) | Then |
|---|---|
| yes / no / yes | table 3. The patch goes into the next kernel |
| yes / yes / no | table 4 |
| yes / yes / yes | another table, or another cause such as the link to the panel |
| no in A | the page does not show the fault, nothing follows |

## Safety

- cat5 compiles one small file against the finished kernel folder and compares its build number with the running kernel first. That folder is only read.
- The module loads only if this very panel driver with these very slices is there. Nothing is written to the panel, nothing is installed.
- A wrong table spoils the picture, no more [SOURCE]. Every end of the script unloads the module, also an error. `inner-lines off` after an interruption.
- If the screen goes off in between, our panel driver sets table 1 again. The script notices and stops.

## For the next kernel

`0001-inner-panel-own-ranges.patch`: table 3 as the default, 0 to 2 stay selectable. **In no recipe.** It applies to our driver, and the file compiles by itself.

## Checked and not checked

- **Shown** (`test-lines`, passes): tables, model, module logic, phone part and the whole session with a stand-in phone, with faults put in on purpose that it has to notice. The real module compiles without a warning. The page is exact to the pixel in Chrome at scales 1, 2, 2.5, 2.7 and 3. At 2.25 it was not, which does not matter for the lines.
- **Assumed:** that this phone's stock system has no flag either. I only saw Motorola's public files. The stock `dtbo.img` on cat5 would show it: `grep -c novateck-ic dtbo.img` should give 0.
- **Not checked:** anything on the phone, and compiling the module on cat5.

Also in this branch: a correction in [my camera handoff](oneli-camera-quality.md). Item 0 was in the queue, my copy was out of date, and a slow app is not the cause.
