# Cover screen · handoff · 23 December 2026

**24 December, 00:29: `iris3-cover3` tested in the dock and installed by the owner.** It replaces `iris3-cover2`, which had a serious fault: with cover and monitor connected, both could stay black once the desktop session started or the monitor was connected again. The login screen worked, and without the monitor the cover came back. Kernel log: `vblank timeout: 808218c0`, `wait for commit done returned -110`.

Cause, from the log and the code: when the cover output is switched off, Linux leaves it marked active in its control block (`CTL_INTF_ACTIVE`). If the monitor gets that block next, the hardware waits for both. Qualcomm fixed the same in its Android driver (I7f21ef46178ce3943ee85abdf29f7cdef93d7c52), Linux has not. Fix: [0002](../../tools/native-shell/optional/cover-display/0002-dpu-cmd-encoder-ctl-cleanup.patch), built from `da2db12`.

**The cover screen works as a second desktop screen, together with Iris decode and the battery and heat monitoring, in one image. The owner first installed it on A on 23 December at 20:09.**

| Installed on A | |
|---|---|
| Image | name in `~/oneli/shell/iris3-cover3.image`, SHA-256 in `iris3-cover3.sha256`, both on cat5 |
| Release | `7.3.0-rc6-dpdiag-iris3-cover3-g6ae444199945-dirty` |
| Built from | `da2db12` on `claude/dp-replug`, on cat5. Later commits change documents only |
| Way back | `install-monitoring --back` flashes Iris2 `2ccb7fe8`. Its modules are still on the phone |

## For Astra

1. **Merged as PR 30; the fix above follows in its own pull request.** PR 30 contains `claude/oneli-monitoring` (`e9e6de7`) and `claude/cover-display` (`3adfaaf`) completely, so neither needs a merge of its own. The default patch list and default settings are unchanged; in shared files, `build-lynx.sh` and `dp-up` handle the cover driver only if it was built.
2. **The monitoring candidate was installed before your release, on the owner's decision.** No sustained load has run. The hold stays until the logs are reviewed.
3. **Camera session: one change is needed first on `claude/oneli-camera`.** `oneli-camera health save` records `display DSI-1 connected` on the installed image. The camera kernel has no cover driver, so `health check` would report REGRESSION and end the session although nothing is wrong. Proposal: leave `DSI-*` out in `health_now()`. This comes from reading the script, it has not been run.
4. **Camera runbook values** for the installed desktop: `ID` is the eight digits in `cat ~/oneli/shell/iris3-cover3.image`, `REL=7.3.0-rc6-dpdiag-iris3-cover3-g6ae444199945-dirty`. The earlier values for cover2 are no longer valid. **The camera branch now builds on main `74a0e8e` with the cover included. It needs this fix as well (merge `claude/dp-replug`, tested as conflict-free) and the new installed image as its baseline**, otherwise its kernel can turn both screens black in the dock.
5. **Camera and cover in one kernel later:** both patches add an include at the same place in `sm8475-motorola-oneli.dts`, so one of them needs a line moved. The camera session does not need this.

## Results on the phone

| Check | Result |
|---|---|
| Picture | complete on all sides, 800x573, right colours, 59.8 pictures per second in the test program, no flicker seen |
| Start after power-on | lights up by itself, panel answers 0x9c at the first start |
| KDE in the dock | desktop on cover and monitor, tested by the owner on `iris3-cover3` before he installed it |
| Brightness, off, on | work in the test program |
| Decoder, monitor output, battery log, heat log | installer checks pass, decode bit exact |
| **Not checked with the installed image** | screen timeout, KDE brightness slider, sound, long use |

`cam_therm` read 60 to 63 °C in every run, its neighbours 34 to 37 °C, and the owner felt no heat at the camera. Treat it as wrong. It is not part of the surface estimate or of a warning. `conn_therm` stays unusable, as expected.

## What is in the patch

[Patch](../../tools/native-shell/optional/cover-display/0001-oneli-cover-display.patch), optional, on 6ae44419. Panel: BOE 2.69", DSI1, two lanes, command mode, no compression. Inner screen not touched.

| Part | Why |
|---|---|
| `panel-oneli-cover` | Motorola's start sequence, supplies L2C and L3C, reset 123, enables 128 and 127, refresh signal 87, brightness 0 to 255 |
| 480 Mbit/s per lane | Motorola uses 394. That gave 44 pictures per second after a good start, 480 gives 60. Above Motorola's value: watch for picture faults in long use |
| SM8475 display PHY values | from the Nothing Phone 2 port |
| **PHY reset with running clocks** | see fault 1 |
| **Link restart after a lost picture** | see fault 2 |
| **600 lines for the panel, 573 for Linux** | see fault 3. `motorola,panel-lines = <16 600>` in the device tree. Other screens are unaffected |

`dp-up` loads the panel driver before `msm`. **Without it there is no display device at all, the external monitor included.** The build and the installer stop if it is missing.

## Three faults found and solved

**1. Black after every power-on.** The first start was silently ignored, any later off and on worked. Panel power (full power-off, two tries) and clocks (registers equal in both starts) were ruled out on the phone. Cause: Linux resets the PHY before the controller's clocks are on. Motorola turns them on first and also sets bit 24. With Motorola's order the panel answers at the first start. This was in the first RAM tests too, where I noted the failed answer as harmless: the test program itself switched the screen off and on.

**2. Picture split and shifted.** Seen once, around docking: one picture never finished (`frame done timeout`), and every later one was shifted until the cover was switched off and on. Linux restarts its display controller after that but not the DSI link. Now it does both and logs "link restarted after a lost picture". **The repair itself has not been seen working yet**, and what stopped the picture is open.

**3. Hidden lines.** The panel takes 600 lines, 573 are visible, as in Motorola's specification: 16 hidden at the hinge, 11 at the cameras, measured with a ruler picture. The panel ignores a smaller window (starting lines 0, 8 and 16 tried live) and shows a strip of random memory if it gets fewer lines. So it always gets 600, and Linux sees the visible part.

## Tools

- `build-monitoring`, `install-monitoring` in [optional/monitoring](../../tools/native-shell/optional/monitoring): build on cat5, trial from RAM, `--keep`, `--check`, `--back`. `compare-image` allows exactly the listed changes against Iris2. The trial now keeps NetworkManager on cat5 from removing the USB address, which had cut off a check.
- `cover-wake`: did the off and on for fault 1. Not needed any more, still in the installed image, and can go with the next build. `cover-wake --ruler` shows the line ruler.
- `link-compare`: compares the link's state before and after an off and on. **Never read `/sys/kernel/debug/regmap/af00000*`: it crashed the kernel.**
- `ramboot`: the RAM test kit of 15:48 and 17:46. Not run again with the current driver.

## Open, no action needed now

- Touch: Parade TMA525B, works in a RAM trial, not installed, see [cover touch](oneli-cover-touch.md).
- Hinge sensor, inner screen (CSOT NT37701A, compressed, harder).
- KDE chooses a large scale for this small screen. It is a setting: `kscreen-doctor output.DSI-1.scale.1.25`.
- OLED burn-in: use low brightness and a timeout. The installed system came up at 255 of 255.
- 1366x768 on the external monitor is slanted with every kernel, independent of the cover. 1360x768 is straight. See branch `claude/dp-1366`, `docs/notes/dp-1366x768-2026-12-23.md`.

## Sources

Motorola [display device tree 80b207bf](https://github.com/MotorolaMobilityLLC/kernel-display-devicetree/tree/80b207bf35be5da38375e755506f136558ad24b5/display), [board device tree 90fa7be1](https://github.com/MotorolaMobilityLLC/kernel-devicetree/tree/90fa7be1db5bd47202673d4431408659149a7359/qcom) and display-drivers (`dsi_ctrl_hw_cmn_phy_sw_reset`) · Nothing Phone 2 [PHY values](https://github.com/denialwm/linux-perpetua/commit/160e948c14bbf786e24262f962433b98697c2f16) by Simayon. All GPL-2.0. The running log of the day, with every failed attempt, is in this file's history up to `a97aef9`.
