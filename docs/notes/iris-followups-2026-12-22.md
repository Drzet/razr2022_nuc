# Firefox drops, Vivaldi colour, HEVC 10-bit · offline review · 22 December 2026

No phone access and no kernel build for this note. Each question ends with one short owner test that would decide it. All three tests are in `tools/oneli-video/followup-checks`.

| Question | Answer now | Confidence |
|---|---|---|
| Firefox frame drops | Not the decoder. Most likely Firefox's frame timing on Wayland | medium, untested here |
| Vivaldi colour offset | Hardware path converts with the BT.601 matrix, software path with BT.709 | high for the matrix, open which component chooses it |
| HEVC 10-bit | Worth testing directly, no kernel build needed. Applications need work in the VA-API bridge first | high for the source reading, hardware unproven |

## 1. Firefox drops frames

Measured, 5 s clips, one run each and varying a lot between runs:

| | CPU | Chip |
|---|---|---|
| Firefox, 60 FPS | 88 to 144 of 300 | 57 to 115 of 300 |
| Firefox, 30 FPS | 42 of 150 | 27 of 151 |
| Vivaldi, 60 FPS | 1 to 15 of 300 | 1 to 3 of 300 |

It happens without the decoder, at half the frame rate, and not in Vivaldi on the same desktop and GPU. That excludes the decoder and the driver as the main cause. Four rendering and zero-copy settings made no clear difference.

Firefox 153 counts a frame as dropped in three places [SOURCE]: the decoder, `VideoSink` (frame already too late to send) and the compositor (`ImageComposite`: a newer frame was due at the next repaint). Repaints follow Wayland frame callbacks (`WaylandVsyncSource`). A late or irregular callback therefore skips frames even when decoding is fast.

Candidates, most likely first [INFERRED]:

1. **Callback timing.** An open Mozilla report, [bug 2052451](https://bugzilla.mozilla.org/show_bug.cgi?id=2052451), describes 17 and 49 drops in a 20 s 4K60 clip with Wayland vsync and none without, with hardware decode working. Other hardware, so a lead, not proof.
2. **Drawing too slow.** Firefox used 13 to 18 s of CPU for 5 s of video. Software drawing would explain that; the log shows the GPU import working, but the renderer in `about:support` was never recorded.
3. **Frames late before drawing.** `VideoSink` would log them.

Test, about a minute: `followup-checks firefox`. It plays the clip with `widget.wayland.vsync.enabled` on and off, twice each, in throwaway profiles, and counts where frames were lost. Large fall without vsync: candidate 1. No change and "late, not sent" high: 3. No change and "lost drawing" high: 2. The setting is a diagnosis, not a recommended permanent change.

## 2. Vivaldi: green is off on the chip

Measured against software: red and blue equal, green about 1.24x - 30, mean difference 8.7. The test clip carries no colour description.

Simulation: the same BT.709 picture converted with the BT.601 matrix gives

| | Red | Green | Blue | Mean difference |
|---|---|---|---|---|
| predicted | 0.996x + 0.4 | 1.236x - 30.0 | 0.997x + 0.3 | 8.1 |
| measured | equal | about 1.24x - 30 | equal | 8.7 |

BT.2020, full range and swapped chroma do not fit. The decoder is not involved: its pictures are bit exact, and Firefox shows the same pictures with a difference of 3.2.

Open: whether Vivaldi drops the colour description or only guesses differently when there is none. Most published HD video is tagged BT.709, so untagged-only would rarely matter.

Test, about a minute: `followup-checks vivaldi`. Two files with identical coded pictures, one tagged BT.709, one not. Difference small with the tag: only untagged video is affected, no fix needed. Both large: the hint is lost between Chromium and Mesa, and that is where to look next.

## 3. HEVC 10-bit

| Layer | State |
|---|---|
| Kernel, as built | has the 10-bit path: P010 output, Main 10 profile, bit depth up to 10 in the capability table that SM8450 uses [SOURCE] |
| Upstream | [10-bit Iris series](https://lwn.net/Articles/1073914), tested by its author on SM8550 and SM8650, not on SM8450/8475 |
| Firmware `vpu20_4v` | unknown until tried |
| FFmpeg 7.1 and 8.0 | V4L2 wrapper has no P010 [SOURCE], so `decode.py` cannot test it |
| GStreamer | can request P010 from a V4L2 decoder |
| Our VA-API bridge | 8-bit only: NV12 surfaces, 10-bit profiles hidden, and its HEVC header code labels every 10-bit stream as BT.2020 HDR, wrong for ordinary 10-bit |
| Diting, same chip family | lists 10-bit as advertised but delivering only NV12 |

Feasible in two steps. First the direct test: `followup-checks hevc10` decodes 60 synthetic Main 10 pictures with GStreamer into P010 and compares them with software. The path has never run on this phone, and internal buffer sizes for 10-bit are unproven on this chip, so a decoder error or reset is possible. **It should run only after Astra agrees.** Only if it passes: P010 surfaces and export, Main 10 profile and correct colour signalling in the bridge. If it fails, the fault is in kernel or firmware and needs a reviewed kernel change.

Main benefit is HDR and 10-bit streaming; 8-bit covers ordinary use. Nothing depends on it now.

## Order

Lynx streaming first. The Firefox and Vivaldi checks fit any docked session. 10-bit last.
