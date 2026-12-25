# Next desktop kernel in3 · 25 December 2026

**Written and tested off the phone. Not built. The build waits for the ADSP run (item 3 of the queue `5c72e621`).** Then one build and one RAM start, both released. `boot_a` only after Astra's look: she puts the SHA-256 of the image into `in3/released-boot_a`.

in3 = the installed in2 (`b1cab736`), unchanged, plus `g01` and `g02` from `claude/gmu` against the lost answers of the graphics chip's power controller. No setting, no device tree change. Everything in `tools/native-shell/optional/in3`, the patches in `optional/gmu`, byte for byte as in `a6cbad15` (the queue writes `a6cbad14`, that commit does not exist).

| Command on cat5 | Does |
|---|---|
| `build-in3` | copies in2's kernel folder on cat5 (no download), builds in `~/oneli/in3`, checks the finished image against the installed in2 |
| `try-in3 start` | the one RAM start with all checks, then back to in2 after Enter. A second `start` is refused, `checks` can be repeated while in3 runs |
| `try-in3 back` | in2, modules of in3 off the phone |
| `install-in3 check, go, finish, back, status` | `go` refuses without the release. `back` gives in2 from any state. Clock, rotation and fold program stay |

## Checks

- `check-recipe source`: the recipe of in2 as a whole by its known digest `89efb0d7…`, then the two patches by content and order, then the name as the only setting. Never says PASS. Recipe of in3: `983f0692ebaddf581ce6f94fa77f6c2968c437fdf5a2c6d2599c6b58e60baf8b`.
- `check-recipe build IN2.img NEW.img`: only this says PASS. Device tree identical in every node and property, settings differ in the name only, start files as in in2.
- The graphics driver is a module, so the image cannot show it. `build-in3` checks its source file in the kernel folder: `a6xx_gmu.c` must be git blob `dcc9b589…`, computed here from base, `0011`, `g01`, `g02`.
- `test-recipe`: 24 wrong versions refused, 3 right ones pass. `test-trial`: build, session and installer against a stand-in phone, 57 cases. `test-session`: 11 cases with the real `oneli-gpu`.

## RAM start, two steps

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
