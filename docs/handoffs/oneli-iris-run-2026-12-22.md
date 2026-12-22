# Iris decode build and test · 22 December 2026

Chronological log, kept as written during the day; later entries correct earlier ones. Current state: [Iris handoff](oneli-iris.md). One-off scripts named here and not in this tree are at [the tested branch, 0ea4f67c](https://github.com/Drzet/razr2022_nuc/tree/0ea4f67cca37aaed00b468d36ff8548fc03d1d3c/tools).

Scope from Astra, relayed by the owner 22 Dec 16:56: keep the PID 1 guard, build the optional Iris image, verify registration and direct H.264, then VA-API, browser, Moonlight. No further dedicated cold-start tests.

Contents: current default (no ADSP audio) + PID 1 guard + `tools/native-shell/iris/options.sh`. Nothing else.

Offline check here (clang, stand-in config without the producer artifact): all 18 default and 4 Iris patches apply in order; `VIDEO_QCOM_IRIS=m`, `SM_VIDEOCC_8450=m` and the `-dpdiag-iris1` release survive the trim list; Iris, VIDEOCC and the oneli DTB compile; the DTB has the decoder node enabled. No image built, nothing run on the phone.

Rollback: image `oneli-shell-69a1eefa.img`. Its modules stay on the phone, because the Iris build has its own release name.

Order: [build and archive check](oneli-iris.md#integration-for-claude) → push the full module set → flash → `check.py --live` → `decode.py h264.mp4 h264-direct --direct-only` → stop and review → [VA-API and browser](oneli-video-userspace.md).

**Built on cat5, 22 Dec 17:10, from 306e40f:** `oneli-shell-afd7e99b.img`; modules `7.3.0-rc6-dpdiag-iris1-g6ae444199945-dirty`, 400, stamp 7e57960f86076d16674f968a02823362, tar SHA-256 `894e2bc27e164bfbb5f30093cd8f93ff19ab95d15024a6bc6788d7f0fb425908`. Archive check passed.

**Flashed, 22 Dec 17:18.** The first start had only the boot subset (`Debian none`): the pushed set had not reached the disk before fastboot. Pushed again, synced, restarted: `full set kept (400)`. `push-modules` now syncs.

**Registration passed, 17:26:** `check.py --live` reports one decoder, `/dev/video0`, no encoder. Local `vpu20_4v.mbn` SHA-256 `9582ea4c5565408bd3e5ba6f8fffc7881f226cae001b6fcd7a0c868de9add9af`. Next: `tools/native-shell/iris/run-direct` (direct H.264, compared frame by frame with software decode).

**Direct H.264 passed, 22 Dec 17:31.** First hardware decode on oneli. testsrc2 1920x1080 at 60 FPS, 5 s, High, B frames, 12 Mbit/s target.

| Run | Frames | Bit exact | FPS incl. hashing and readback | CPU s | Battery C |
|---|---|---|---|---|---|
| software | 300 | reference | 99 | 7.6 | 31.0 |
| direct | 300 | yes | 51 | 6.3 | 31.0 |
| direct-restart | 300 | yes | 52 | 6.3 | 31.0 |

No kernel messages. This proves correct output and clean reopen. It does not measure decoder speed: hashing and copying every frame to the CPU are included, and the 51 FPS figure is below real time for this clip. Playback without readback is still to be shown. Next: `install-va`, then `run-direct --render /dev/dri/renderD128`.

**VA-API, 22 Dec 17:33: not passed.** The bridge installs and lists H.264, HEVC Main and VP9 profile 0. Direct decode passed twice again; VA-API returned 292 of 300 frames, then FFmpeg failed.
Cause [SOURCE]: the bridge sets the V4L2 display-delay controls to get pictures in decode order, but our driver does not have them. The Diting kernel does (its patch 0083). Without them the firmware holds back pictures for reordering, and the last ones never arrive for a frame-by-frame client. Whether the 292 frames were exact was not checked.
Fix: `iris/0005`, adapted from Diting 0083, now in `options.sh`. Compiles with clang here. `iris/update-module` rebuilds and replaces only `qcom-iris.ko`, then reruns the tests. No image change.

**First 0005 (0a6da16) was wrong, 22 Dec 17:40.** `git apply` matched the look-alike `milos` list, so the module built and ran but SM8450 never got the controls. Claude saw the offset and did not check it. The live check stopped the run before the VA-API test. Corrected: the controls are in `inst_fw_cap_sm8550_dec`, which SM8450 uses through `IRIS_HFI_GEN2_COMMON_DATA`; the patch has wider context, and `update-module` rebuilds the driver source from scratch and checks the list.

**VA-API with 0005 in place, 22 Dec 17:51: 295 of 300, all 295 exact, decode order confirmed.** 296 pictures came out of 300 frames, then a timeout. Through most of the run exactly one picture comes out per frame fed. Reading [INFERRED]: the bridge has 16 CAPTURE buffers, each surface keeps one until reuse, and FFmpeg's dynamic pool holds more than that, so the decoder is starved once no new frame frees a buffer. Fix: `0004-enough-capture-buffers.patch`, 32 buffers for at most 32 surfaces, package `0.1.0+oneli2`. Test: `install-va build`, then the same run.

**VA-API passed, 22 Dec 17:55, package 0.1.0+oneli2 built on cat5.** 32 CAPTURE buffers. H.264 1080p60: 300 of 300 frames, all bit exact, decode order, no timeout, no kernel messages. 52 FPS including hashing and readback, 6.6 CPU s (software 99 FPS, 7.3 s), battery 31.0 C. The buffer reading above is confirmed by this result. HEVC and VP9 not tested yet.

Next: browser. `stage-browser` copies the kit to the desktop user; then `~/video-test/run` in a terminal on the docked phone. Reference [SOURCE, Diting]: Firefox needs only `media.hardware-video-decoding.force-enabled`, Chromium-based browsers need VA-API feature flags. The kit sets both in throwaway profiles.

**Browser, first run, 22 Dec 18:02, docked: decoded on the chip, test inconclusive.**

| Browser | Mode | Frames | Dropped | Chip pictures | Matched samples, mean RGB difference |
|---|---|---|---|---|---|
| Firefox | software | 301 | 161 | 0 | |
| Firefox | hardware | 410 | 277 | 300 | 3, 117.9 |
| Vivaldi | software | 300 | 113 | 0 | |
| Vivaldi | hardware | 300 | 105 | 300 | 15, 8.5 |

Both browsers opened Iris and got all 300 pictures through VA-API. Drops are as high in software, because the page read every frame back during playback, so neither the drops nor the few matched samples say anything about the picture. `browser.py` now plays the clip without readback, records whole-system CPU time, then compares six paused stills. Checked here with headless Chromium in software only.

**Browser, second run, 22 Dec 18:06, docked (91c93f6).** Playback without readback, then six stills. CPU is busy time of the whole phone during playback.

| Browser | Mode | Frames | Dropped | CPU s | Mean RGB difference of stills |
|---|---|---|---|---|---|
| Firefox | software | 300 | 144 | 23.1 | |
| Firefox | hardware | 357 | 281 | 21.1 | 118.0 |
| Vivaldi | software | 300 | 1 | 18.0 | |
| Vivaldi | hardware | 300 | 3 | 9.4 | 8.7 |

Vivaldi plays smoothly on the chip at about half the CPU time; the colour difference is open. Firefox fails: heavy drops (also in software) and stills that do not match. Next: `compare-stills.py`.

**Stills, 22 Dec 18:07.** Firefox hardware: all six are one flat colour, RGB 0/77/0, which is what an all-zero NV12 buffer looks like. So decoding works and Firefox shows an empty buffer. Vivaldi hardware: real picture; red and blue match software, green is about 1.24 x software - 30 (open, small).
Reading [SOURCE, Firefox esr140]: unless its zero-copy flag is on, Firefox copies every VA-API frame into its own buffer with the GPU (`CopyYUVDataImpl`). A copy that writes nothing would give this picture [INFERRED]. `firefox-variants` tries no copy, GPU drawing, and both.

**Firefox cause found, 22 Dec 18:13-18:14** (Firefox 153.5.1 ESR, Mesa 26.1.6). The copy theory above is wrong: this version already takes frames without a copy, and all four settings gave blank stills. With `V4L2VA_OWN_BUFFERS=1` the surfaces own their buffers and the decoder writes into them, as with Chromium: all six stills are real, mean difference 3.2. So the GPU sees zeros in buffers allocated by the decoder and exported to it, while the CPU reads the same buffers correctly. Why is not traced.
Fix: `0005-surface-owned-buffers.patch`, package 0.1.0+oneli3, default on.
Open: Firefox still drops 88 of 300 frames in software and 115 in hardware, against 1 and 3 in Vivaldi, so that is Firefox drawing, not decoding. `phone-update` builds the package on the phone and repeats FFmpeg, both browsers and Firefox at 30 FPS.

**Package 0.1.0+oneli3, built on the phone in 16 s, 22 Dec 18:21, docked.** One run each.

| Test | Result |
|---|---|
| Direct H.264, and restart | 300 of 300 bit exact, both |
| FFmpeg VA-API, 32 surface-owned buffers | 300 of 300 bit exact; 38 FPS and 12.0 CPU s with readback |

| Browser, clip | Mode | Dropped | CPU s | Stills, mean RGB difference |
|---|---|---|---|---|
| Firefox, 60 FPS | software | 144 of 300 | 17.5 | |
| Firefox, 60 FPS | hardware | 61 of 300 | 14.1 | 3.2 |
| Vivaldi, 60 FPS | software | 15 of 300 | 12.4 | |
| Vivaldi, 60 FPS | hardware | 3 of 300 | 9.2 | 8.7 |
| Firefox, 30 FPS | software | 42 of 150 | 14.7 | |
| Firefox, 30 FPS | hardware | 27 of 151 | 13.6 | 3.3 |

Both browsers decode on the chip and show a real picture without a switch. All three browser runs print CHECK, not PASS: the script's limits are difference under 3 and at most 15 drops. Vivaldi misses only on the known green offset, Firefox on drops and slightly on colour.
Cost of oneli3: FFmpeg readback was 52 FPS and 6.6 CPU s with oneli2. Likely slower CPU reads from surface-owned buffers [INFERRED, one run each]. It affects programs that copy frames back to the CPU, not zero-copy display.
Open: Firefox drops frames in software and at 30 FPS too, so decoding is not the main cause; not traced. Vivaldi's green offset. Software drops vary a lot between runs (Vivaldi 1 and 15), so treat CPU and drop figures as rough. HEVC and VP9 untested.
Next: Moonlight, starting with the read-only `moonlight-check`.

**Moonlight without a host, plan, 22 Dec 18:2x.** The owner's streaming PC is asleep. Moonlight tests decoders by itself at startup with one built-in frame [SOURCE, moonlight-qt 14fdddd: `getDecoderInfo`, HEVC first, H.264 only if hardware HEVC fails]. `moonlight-probe` installs it and reads that test. It shows whether Moonlight picks the chip, not playback. Then, for a real stream, Sunshine on cat5 with software encoding: a Pi 5 has no H.264 encoder, so its result says nothing about latency with the real host.

**Moonlight startup test, 22 Dec 18:26, moonlight-qt 6.2.0-1 from the publisher's repository (ARM64, Debian 13).** No VA-API line in the summary. Moonlight opened the Iris decoder through FFmpeg's `hevc_v4l2m2m`, not through the VA-API bridge. One attempt with the DRM renderer failed (`Operation not permitted`). "Decoder chosen" appears, but the summary drops repeats, so it does not show for which attempt, and `moonlight-probe` only accepted VA-API as a pass. Verdict open. `moonlight-why` shows whether this build contains VA-API, and the attempts in order.

**Moonlight, attempts in order, 22 Dec 18:35.** The packaged build has no VA-API and carries its own FFmpeg. HEVC 10-bit and AV1: no hardware route. HEVC 8-bit: `hevc_v4l2request` fails (not this kind of decoder, harmless), then `hevc_v4l2m2m` opens Iris with NV12 as `drm_prime` and is chosen. **Moonlight's own test frame passed on the chip** [SOURCE, v6.2.0 `tryInitializeRenderer`: a startup test is always `TestFrameOnly`, any decode or import error logs "Test decode failed", and success is not logged]. `moonlight-probe` waited for a success line that this mode never prints. H.264 was not tried, because HEVC succeeded first.
Limits: one HEVC frame, and the test only imports the buffer, it does not look at the picture. This route shows decoder-owned buffers, the kind that came out empty in Firefox, so a real stream may be blank [INFERRED]. Fallback: v6.2.0 compiles with VA-API (checked on x86, not on the phone).

**YouTube, 22 Dec 18:37, owner's photo:** VP9 8-bit 3840x2160 at 25 FPS, 0 of 838 frames dropped, viewport 1280x720. The browser and whether the chip decoded it are not shown.
Follow-up 18:42, same video still playing: 275 Iris interrupts in 5 s, about two per frame at 25 FPS. **So VP9 4K25 on YouTube decodes on the chip in the owner's normal browser session**, without the test flags. Browser not named yet; correctness of the VP9 output not checked frame by frame.

**Moonlight stream kit.** `stream-host` (cat5) unpacks Sunshine 2026.914.233613, checksum pinned, without installing it: software H.264, virtual 1080p screen with a moving picture, 3 hour limit. `moonlight-stream` (phone) pairs and streams 1080p60 H.264 with the chip, then with the CPU, 20 s each, and prints Moonlight's own statistics. Rehearsed end to end on x86 with software decoding; not yet run on cat5 or the phone. It compares decoders on one local network. It does not measure delay with the real host.

**Stream test, first try, 22 Dec 18:56:** the phone could not reach Sunshine on cat5 over Wi-Fi (different /24 networks) or WireGuard. No stream, no decoder result. `cable-link` now sets temporary addresses for a direct cable between the dock and cat5 (172.16.43.1 and .2); both stream scripts call it.
Second try, 18:59: cable link up on both ends, cat5 still not reachable. The owner names ufw on cat5. Test rule, phone to cat5 over the cable only: `sudo ufw allow from 172.16.43.1 to 172.16.43.2`; `stream-host stop` removes it.

**Moonlight stream, 22 Dec 19:01, docked, cable to cat5, 1080p H.264, packaged Moonlight 6.2.0 (V4L2, no VA-API).** Sunshine and network worked: 0 % lost.

| Decoding | Arrived FPS | Shown FPS | Late | Decode ms | Iris interrupts | CPU s |
|---|---|---|---|---|---|---|
| chip, `h264_v4l2m2m` | 34.2 | 4.8 | 42 % | 5.4 | 1571 | 54.1 |
| CPU | 36.0 | 36.0 | 0.2 % | 4.6 | 0 | 19.1 |

The chip decoded, but this route displays badly and burns CPU; screenshots differ by 53.8 of 255. What was on screen is not reported yet, cause not traced. cat5 delivered about 35 FPS, not 60, so this is not a 60 FPS test.
Next: `moonlight-build` compiles 6.2.0 with VA-API on the phone (same recipe builds on x86, 179 s on two cores), then the same stream again.

**Packaged Moonlight, cause:** mean colour of the chip run is RGB 4/115/0, the picture of an empty buffer. Same decoder-owned buffer problem as Firefox before oneli3. Not usable with this kernel.

**Moonlight with VA-API, 22 Dec 19:14** (built on the phone in 154 s). Real picture: screenshots differ by 3.0 of 255. But 1.8 FPS arrived and 1.6 were shown: some frames came back empty and each stalled the driver for up to 1.5 s, so the network buffer overflowed (95 % lost).
**Cause:** the VA-API driver writes its own H.264 sequence header and chose the level from picture size times references. 1080p with one reference became level 2.2, whose picture buffer cannot hold one 1080p frame [reproduced here with the driver's own function; that this makes Iris reject P frames is INFERRED from the log: the logged failure is a smaller, dependent frame between good full ones]. The first test clip has more references, so it never hit this.
**Fix, package 0.1.0+oneli4:** `0006-h264-level-and-failed-pictures.patch`, level 4.2 for 1080p60, and no waiting for frames the decoder has rejected. `phone-update` now also decodes a clip encoded like a game stream.
cat5 needs about 45 ms per frame, hence about 35 FPS.

**oneli4, 22 Dec 19:19-19:21.** The stall is gone, the level fix is confirmed. FFmpeg VA-API: 300 of 300 bit exact for the first clip and for the game-stream clip, no empty pictures.

| Moonlight with VA-API | Arrived FPS | Shown FPS | Late | Decode ms | Iris interrupts | CPU s |
|---|---|---|---|---|---|---|
| chip | 30.8 | 30.8 | 0 % | 4.6 | 1386 | 13.1 |
| CPU | 33.0 | 33.0 | 0 % | 5.3 | 0 | 19.5 |

**Not a pass: the owner sees many artifacts in the chip run, "rainbow squares in random spots".** The script printed PASS because it judged speed and one coarse screenshot (difference 7.3); wording corrected.
Open: wrong decode or wrong display. Package 0.1.0+oneli5 can record the decoder input and a CRC of each picture (`V4L2VA_DUMP`, off by default). `VERIFY=1 moonlight-stream` compares them with a software decode of the same input and replays that input through the chip, directly and through VA-API.

**Live stream check, oneli5, 22 Dec 19:35.** 744 frames recorded, software decode without errors. The chip returned no picture for 742, live and in a replay through VA-API; a direct V4L2 replay is wrong for 741 of 743. So the artifacts come from the decode, not from the display. Only full frames come out right. My own game-stream clip (same encoder settings, same header values apart from the colour description, which our driver drops anyway) is bit exact, so the header fix of oneli4 was needed but is not the whole cause. The 19:21 "stall gone" only means the driver no longer waits for these frames.
A capture of Sunshine's stream made on x86 shows no unusual header. Next: `stream-dissect` replays the recording with one change at a time (reference count, level, buffer size, start codes, markers, slices, bit rate).

**Steam, for later:** the native ARM64 client's Remote Play uses V4L2 directly, not VA-API ([steam-for-linux #13689](https://github.com/ValveSoftware/steam-for-linux/issues/13689); Valve does not support it on ARM). It would then use decoder-owned buffers, which the GPU reads as empty here, so that kernel problem needs a real fix, not only the VA-API workaround [INFERRED, not tested].

**Artifacts, cause found, 22 Dec 19:40.** `stream-dissect` on the recorded stream, 60 frames on the chip: as recorded 2 right; **with four-byte start codes 60 right**; reference count, level, stated buffer size, frame markers, repeated headers, padding: still 2 right. Re-encoded with 1, 3 or 4 slices or constant bit rate: 60 right.
The VA-API driver wrote `00 00 01` everywhere. The standards require one more zero byte before parameter sets and before the first slice of a picture. My test clip decoded even without it, so not every stream shows the fault; why is not traced.
Fix: `0008-four-byte-start-codes.patch`, H.264 and HEVC, package 0.1.0+oneli6. The live test is still to be run.
Also seen: repeated kernel warnings from the packaged Moonlight's V4L2 run (19:01). `kernel-warnings` lists them; they may bear on the empty decoder-owned buffers.

## Moonlight result, 22 Dec 19:46: PASS on the chip, 0.1.0+oneli6

- Live 1080p H.264 stream: 739 frames, 0 without a picture, **0 of 739 differ from a software decode**; the same for a direct and a VA-API replay. 33.1 FPS arrived, 33.1 shown. The owner saw a perfect picture.
- FFmpeg VA-API: 300 of 300 bit exact for both clips.
- Needed: Moonlight 6.2.0 built with VA-API (`moonlight-build`) and the driver package oneli6. The packaged Moonlight has no VA-API and shows green.
- Not shown: 60 FPS (cat5 encodes about 33), delay with the real host, HEVC streams, long runs.

**Decoder-owned buffers, lead.** During the packaged Moonlight's run the kernel warned repeatedly in `__arm_lpae_unmap`, called from `msm_gem_close` -> `msm_gem_vma_unmap`: closing a shared buffer found no page-table entries for it in the graphics address space. If those buffers were never fully mapped for the GPU, it would read nothing, which fits the empty pictures [INFERRED]. `kernel-warnings` now also reads the journal and lists graphics faults. No kernel change made or built.

## Empty decoder-owned buffers: cause found, 22 Dec 19:55

- **Evidence on the phone:** 123 `gpu fault ... dir=READ type=TRANSLATION source=UCHE`, first at 1123 s, and more than 7,000 `__arm_lpae_unmap` warnings, all from the Firefox and packaged-Moonlight runs that used decoder-owned buffers. None listed after the driver switched to surface-owned buffers.
- **Mechanism** [SOURCE, our tree]: `CONFIG_DMABUF_DEBUG` is on by default when `DEBUG_KERNEL` is on, which the arm64 defconfig sets. `dma_buf_wrap_sg_table()` then hands importers a page list with length 0. `msm_iommu_pagetable_map()` walks that length, maps nothing and reports success. The GPU reads unmapped memory.
- **Known upstream**, with the same faults and warnings on another Snapdragon playing V4L2 decoder buffers: Rob Clark's series "drm/msm: DMABUF_DEBUG fixes" ([test report](http://www.mail-archive.com/freedreno@lists.freedesktop.org/msg47617.html)), and a revert of the default ([qualcomm-linux #1967](https://github.com/qualcomm-linux/kernel-topics/pull/1967)).
- **Proposed fix, not applied or built:** `CONFIG_DMABUF_DEBUG=n`. It touches only built-in code, so it needs a new boot image. Alternative: backport the upstream series.
- **Confirmed on the running kernel, 19:57:** `CONFIG_DMABUF_DEBUG=y` in `/proc/config.gz`.
- **Expected effect:** Firefox and the packaged Moonlight work without the surface-owned workaround, and so may Steam's V4L2 path. Not tested.

Also in the log, unexplained: 16 GMU OOB timeouts at about 1663 s and 3 GPU hangcheck recoveries (`recover_worker` in msm_gpu.c) at about 1673 s (near 18:10), before the four-setting Firefox test. Similar to the GMU stall of 20 Dec.
Owner, 19:55: the display went off and on at that time; perhaps the HDMI cable moved in the dock. The GMU timeouts were logged about 10 s before the GPU resets. Whether a display link event came first is not checked yet.
Kernel log around it, 19:56: at 1655.6 s Firefox's Renderer was causing the unmapped-buffer GPU faults, with 3,541 more suppressed by rate limiting, so the 123 logged faults are a small part. The first GMU timeout followed 8 s later (1663.9 s), the resets at about 1674 s. So the faults may have led to the hang [INFERRED from order]. The excerpt ended at 1655.8 s; display and USB-C events up to the resets are still to be read.
19:58: the kernel log cannot settle it. The flood of unmap warnings overran the buffer ("some messages lost", 194,519 similar notices dropped), so a missing USB or display line proves nothing. Not pursued further. The flood goes away with `CONFIG_DMABUF_DEBUG=n`; if the display blinks or the GPU hangs again after that, the log will be readable. The freeze stays open: cable, GPU faults, or the load from the warnings themselves.

## Integrated build iris2, approved by Astra 22 Dec 20:03

Scope: one build from bbeecb84 with `CONFIG_DMABUF_DEBUG=n`, `DEBUG_KERNEL` kept, patch 0005 built in. No other kernel variant without review.

- **Own release name, `-dpdiag-iris2`.** With the old name, `push-modules` would have replaced the working module set, including the exchanged `qcom-iris.ko`. Now both sets stay on the phone, and flashing `oneli-shell-afd7e99b.img` alone goes back to the working state.
- `build-lynx.sh` could not express `=n` in `EXTRA_CONFIG` (kconfig writes "is not set"); its check now can.
- `iris/build-iris2` (cat5): copies the working image, module archive and replacement module to `~/oneli/private/iris/rollback-afd7e99b`, builds, compares the settings embedded in both images, checks patch 0005 and the module archive.
- Checked here (clang, without the producer settings): all 23 patches apply; the merged settings differ from iris1 only in `DMABUF_DEBUG` and the release name; `dma-buf.o`, the Iris driver and `msm_iommu.o` compile; the stripping code is gone from `dma-buf.o`.

Acceptance (Astra): Firefox with decoder-owned buffers (`V4L2VA_OWN_BUFFERS=0`) and packaged Moonlight over V4L2 show correct chip-decoded pictures; no new GPU translation faults, unmap warnings, GMU timeouts or GPU recoveries during the tests. oneli6 stays as fallback. Then HEVC, 60 FPS streaming and latency as one assignment.

**Built on cat5, 22 Dec 20:11:** `oneli-shell-2ccb7fe8.img`, release `7.3.0-rc6-dpdiag-iris2-g6ae444199945-dirty`. Embedded settings differ from the working image only in `DMABUF_DEBUG` (y to n) and the release name; `DEBUG_KERNEL=y`, 2,731 options. Rollback set saved, including the replacement module.
The archive check then stopped on the module stamp. The stamp is an md5 over a sorted list, and `sort` follows the language setting of the shell, while the check assumed plain byte order [reproduced here; confirmation on cat5 pending]. The boot only compares the stamp in the image with the one written at install, so the order itself does not matter. `check.py` now accepts the same list in any installed language's order and nothing else; `build-lynx.sh` sorts in byte order from the next build on. No rebuild.
Install: `iris/install-iris2` (rehearsed against a stand-in phone), `--back` returns to `oneli-shell-afd7e99b.img`.
20:17: `build-iris2 --check` passed on cat5. Acceptance test ready: `tools/oneli-video/accept-iris2` (Firefox with decoder-owned buffers, packaged Moonlight over V4L2, VA-API fallback, and a count of new GPU faults, unmap warnings, GMU timeouts, GPU recoveries and lost log messages from a marked point in the kernel log). For Moonlight's V4L2 route the pictures cannot be compared bit for bit; the test uses a screenshot against the CPU run, and the owner's eyes decide.
**iris2 installed, 22 Dec 20:38** (owner pasted the last lines only): `install-iris2` reached its end, which requires the iris2 release running, boot_a equal to the built image, 400 modules, `DMABUF_DEBUG` off with `DEBUG_KERNEL=y`, the decoder registered, the decode-order controls present and a direct H.264 decode; that decode reported pass. Next: acceptance on the dock.

**iris2 acceptance run, 22 Dec 20:47, docked: all checks passed.**

| Check | Result |
|---|---|
| Firefox, decoder-owned buffers ("Allocated 32 CAPTURE buffers (MMAP)") | 6 of 6 stills real, difference 3.17 (118 before); 57 of 300 frames dropped, 135 in software |
| Packaged Moonlight, `h264_v4l2m2m`, no VA-API | 26.3 FPS arrived, 26.1 shown; screenshot difference 2.0, mean RGB equal to the CPU run (green 4/115/0 before) |
| VA-API fallback, oneli6 | game-stream clip bit exact |
| GPU faults, unmap warnings, GMU timeouts, GPU recoveries, lost messages | 0 each |

Two points open before it counts as accepted: the owner's view of the picture, and an independent look at the kernel log. The script reported 0 new kernel lines of any kind, which a failed log reader would also show; it now writes a marker line and must find it again. For this run, `kernel-warnings` over the whole boot decides.

**iris2 accepted, 22 Dec 20:49.** The owner reports a clean picture in the packaged Moonlight. Independent log count over the whole boot: only the 4 known `clk-rcg2.c` "didn't update its configuration" warnings at 11.4 s, present in every earlier boot, good or bad; no graphics fault, unmap warning, GMU timeout or recovery. They also show that the log is being read.
`CONFIG_DMABUF_DEBUG=y` was the cause of the empty decoder-owned buffers. oneli6 stays installed as the VA-API route.

## Qualification: HEVC, 60 FPS streaming, latency

| Part | Needs | State |
|---|---|---|
| HEVC decode, two 1080p60 clips, direct and VA-API, bit exact | phone only | `tools/oneli-video/hevc-check` ready |
| H.264 and HEVC streams at 1080p60 | Lynx (cat5 delivers about 25-35 FPS and cannot encode HEVC in real time) | waiting for the host |
| Latency: decode, queue, render and network separately, chip against CPU | Lynx, same scene and bit rate | waiting for the host |

Remaining limits: pictures of the V4L2 route in Moonlight are judged by eye and one screenshot, not bit for bit; Firefox drops frames, in software too; Vivaldi's slight green offset; 10-bit is not tested (corrected later: the driver has 10-bit code, see the [follow-up note](../notes/iris-followups-2026-12-22.md)); the 18:10 GPU hang is unexplained and has not come back in this short time.

**HEVC decode, 22 Dec 20:53, iris2 + oneli6: PASS.** Two 8-bit 1080p60 clips of 300 pictures (film: B frames, 3 references; game: no B frames, 1 reference). Direct V4L2, reopened V4L2 and VA-API: 300 of 300 bit exact each, no empty picture, no new kernel warning. Synthetic test pictures only; not tested: HEVC streams, 10-bit, 4K.

`tools/oneli-video/qualify-stream PIN ADDRESS [APP]` is ready for the host part: 1080p60, H.264 and HEVC, each by chip over V4L2, chip through VA-API and CPU, 30 s per run, same bit rate, with Moonlight's arrival, loss, host, network, decode, queue and draw figures and a count of graphics faults. It checks that the stream really used the codec asked for. Rehearsed on x86 with CPU decoding only. It measures delay inside the phone and Moonlight's network figure, not key press to picture.
