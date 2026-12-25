# Inner screen · handoff · 24 December 2026

**Now: desktop candidate `iris3-inner1`, released in `3490ebf1`, item 3. Written and simulated, not built, not run.** Kit in [desktop](../../tools/native-shell/optional/inner-display/desktop). iris3-cover3 plus patches 0001 to 0005, nothing else.

| Tool | Does |
|---|---|
| `build-desktop` | builds in `~/oneli/inner/home`, neither `~/oneli/shell` nor the camera's kernel tree is touched. Stops unless the image differs from cover3 only by the inner display |
| `desktop-trial start` | checks cover3, its modules and the rollback copy, records screens, KDE layout, failed services, network and both battery logs, saves the owner's KDE settings, copies the modules, starts from RAM, reports the panel's first answer, starts a recorder |
| `desktop-trial back` | judges the recording, asks what was seen, restores the KDE settings, restarts to cover3, compares with the record, removes the trial's modules |

- 0004 now logs the first start: `inner panel start 1: status 0x9c at attempt 1` is success at once, `attempt 2` the retry, `NO ANSWER` a failure.
- Screens are identified by their size, not by name. Refresh is counted from the display's own signal, so a missing TE shows as half the rate.
- `cover-wake` now looks for the 800 wide screen. It is not in this image, 0005 does its work at driver start.
- KDE may rearrange itself for a new screen, so its screen and panel settings are put back before cover3 starts. Checked after restoring.

**Second RAM run, 18:45, image `inner2` from `de02d67`:** with 0005 the inner screen and the cover both run at 60 and answer, picture clean (owner), **except the very first start of the inner screen**, which stayed black. One cause left, fixed after the run, compiled, not run:

- The panel reported 0x0c: "display on" arrived, "exit sleep" was ignored. A panel that is reset while awake needs 120 ms before "exit sleep", and the bootloader leaves it awake. Later starts come from a full power-off and work. [INFERRED, fits every start of this run]
- Fix in 0004: wait 120 ms at that first start, and if the panel still does not answer, one full off and on.
- **Correction to the clock explanation below:** exactly 30 pictures per second is what the display controller does when the panel's TE signal is missing, it then waits two refresh periods. A sleeping panel sends none. That also explains the cover's 30, which the clock did not. 0005 is still needed: without it neither panel answered.

**24 December, 18:15 to 18:30: the inner screen works in a RAM run, clean picture with Motorola's compression ranges.** Image `8fc5780a`, built on cat5 from `62386b8`. Not installed. Judged from the owner's photo and video of the second round in the same boot. Back on cover3: boot_a unchanged, cover answers, one failed service, `smartmontools`. Its state before the run was not recorded.

| Picture | Seen |
|---|---|
| FIRST, right after start | complete, right place, busy areas garbled (table 0) |
| SECOND, after off and on | the same, so the first start is not special |
| TABLE 0 | garbled, plain areas right |
| **TABLE 1, TABLE 2** | **clean**: bars, grey steps, text, frame |
| Brightness dim, bright, normal | works |
| Inner and cover together, both orders | both light up, cover clean (owner), inner garbled only because it was back on table 0 |

**Fault found: slow and deaf until both screens have been off once.**

| Time after start | Event | Panel check | Pictures per second |
|---|---|---|---|
| 4.8 s | `disp_cc_mdss_mdp_clk_src: rcg didn't update its configuration` | | |
| 5.4 and 5.7 s | the kernel console lights both screens | neither answers | |
| 8 to 95 s | test, the inner screen goes off five times, the cover stays on | inner: no answer, 5 of 5 | inner 30, cover 30 |
| about 102 s | both off together for the first time, then on | answers 0x9c | 60 |
| 526 to 620 s, second round | all steps again | answers, 6 of 6 | inner 60, cover 60 |

Cause [INFERRED, fits all of the above]: the bootloader leaves the display running, the clock driver cannot park the display clock, and the block never loses power until every screen is off. On 18 December the clock was measured stuck at 85.7 MHz with the same warning; an inner picture then takes 30.2 ms, two refresh periods. The cover's 30 is not explained by that number alone (5.6 ms). cover3 runs `cover-wake`, which switches the cover off and on before anything else is lit, and so probably hides the same fault. This image left it out.

Fix: **0005**, one power-off when the display driver starts, as on the Nothing Phone 2. Compiled, not run.

The GMU firmware message is expected, the image carries no GPU firmware.

**Changed after the run:** `dsc_table=1` is the default in 0004. Compiled, in no image yet. The prediction below, that table 0 is right, was wrong: register 0x91 does not hold the QP ranges, and the panel does not take them from the PPS.

Before the run: Optional: no default build changes. Branch `claude/inner-display`, from main `9216531`. Released for one RAM run, see Session.

Panel: CSOT NT37701A v2, 1080x2400, DSI0, four lanes, command mode, DSC. The name comes from the phone's own boot arguments ([15 December](../notes/claude-2026-12-15.md)).

## For Astra

1. **Nothing open.** Released: one build and one desktop RAM run, see the top.
2. The five patches sit on top of `cover-display` 0001 and 0002. Patches 0001 to 0003 and 0005 change display code shared with cover and monitor, 0004 is the panel. 0005 also adds one function to the power domain core.
3. **Shared files changed on this branch:** `build-lynx.sh` and `dp-up` handle the inner driver only if it was built. The cover's test program got a second build variant, its own pictures are byte-identical to before.
4. **For a later desktop image: the names move.** The inner screen becomes `DSI-1`, the cover `DSI-2`. `install-monitoring`, `try-touch`, `touch-desktop` and `replug-record` look for `DSI-1`, KDE keeps settings by name. Not changed here.

## What was found

| Finding | Evidence | Consequence |
|---|---|---|
| 3.0 V comes from **L11C, not L13C** | Phone is PVT, hwrev 0xC000. Only Motorola's DVT2a overlay lists that board | EVT1 and DVT1b files would give the wrong rail |
| Linux always takes two DSC encoders, this panel has one slice | Code: slice count becomes 0. Fixed for 7.5, tested there on a Xiaomi MIX 4 with the same kind of panel | Patch 0001, same rule |
| One DSC encoder fails on an odd pingpong block | Code reading | Patch 0002. Matters with cover and inner screen together |
| Display clock would be 172 MHz: 15.1 ms of 16.7 per picture | Calculated. The cover fell to 44 pictures per second at 14.6 ms | Patch 0003: 325 MHz, 8 ms |
| **Linux's DSC values match the panel's** | All 16 values in the panel's register 0x91 equal what the kernel computes | Was the default. **Wrong on the phone**, see above |
| Motorola's public driver computes 4 of the 16 differently, and other QP ranges | `sde_dsc_helper.c`, a 2022 Android 13 branch, not this phone's | `dsc_table=1` (now default) and `2`, both clean |
| Nothing Phone 2 (NT37705) needed the VESA QP value, not 8 | Its port, commit cb628a7a | Does not carry over to this panel |

Link: 800 Mbit/s per lane, Motorola's value for 120 Hz on this panel. Refresh 60 Hz. Brightness 0 to 3515, starts at 800.

## Checks done

- Driver, all of `msm` and all panel drivers compile without warnings (clang, W=1) on the cover3 patch stack.
- Patches apply with `git apply`, as in the build script, on cover3 and on the RAM image's shorter stack. The result is the compiled source.
- Device tree against cover3: 18 differences, all for the inner screen.
- DSC values: the kernel's helper compiled on the host and compared with register 0x91.
- Report script tested with a good and a bad log. The RAM image itself was not built.

## Assumed

- Order of the enable lines (107, then 106): as on the cover. Motorola's public driver has the names in the device tree but no code for them.
- Input rails of L12C and L1D are not traced, so the device tree names none.
- The first pictures after the bootloader may be garbled until an off and on (seen on the Nothing Phone 2). The test switches off and on, so it would show.

## Small RAM image

`inner2`, results in `~/oneli/private/inner2`: `build-ramboot`, then `inner-session check`, `boot`, `back`. The report fails on any unanswered panel check, on less than 55 pictures per second on either screen, and if 0005 did not run.

| Result | Next |
|---|---|
| Clean picture, report PASS | Desktop image, with the names from point 4 |
| `unanswered` or 30 pictures per second | 0005 does not clear the state |
| Black, no answer | Rails and enable order |
| No display at all | A driver did not bind: `waiting:` in `/run/inner.log` names it |

## Later

- Touch: Goodix GT9916, I2C 0x5d. **Motorola gives it L13C and L12C**, so it shares L12C with this panel.
- Fold sensor, to switch the screens. Until then a desktop would light the inner one also when closed.
- 90, 120 and 144 Hz: one register (0x2f) and a mode each.

## Sources

Motorola [display device tree 80b207bf](https://github.com/MotorolaMobilityLLC/kernel-display-devicetree/tree/80b207bf35be5da38375e755506f136558ad24b5/display), [board device tree 90fa7be1](https://github.com/MotorolaMobilityLLC/kernel-devicetree/tree/90fa7be1db5bd47202673d4431408659149a7359/qcom), [display driver 88f87eb4](https://github.com/MotorolaMobilityLLC/vendor-qcom-opensource-display-drivers/tree/88f87eb44b13f8b18d85f5384584b6008f126afe) · [one encoder for one slice](http://www.mail-archive.com/freedreno@lists.freedesktop.org/msg49028.html), Alexandru Andrieș, in [drm-msm-next for 7.5](https://lists.freedesktop.org/archives/dri-devel/2026-December/624334.html) · [NT37701 driver for the Motorola Edge 30](https://ratatoskr.run/lkml/2026/04/3510032/t), Val Packett, proposal of April 2026: same mode, same register 0x91, used for comparison only · Nothing Phone 2 [cb628a7a](https://github.com/denialwm/linux-perpetua/commit/cb628a7a71fa6b37abde1d0930215cbd7f065dd7).
