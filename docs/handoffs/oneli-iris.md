# Iris video decoder · 22 December 2026 · qualified on the handset

**H.264 and HEVC 8-bit decode in hardware, in FFmpeg, browsers and Moonlight.** Kernel and userspace remain opt-in; the default build is unchanged. Open: 1080p60 streaming and delay with a fast host, Firefox frame drops, a colour offset in Vivaldi, 10-bit.

Working desktop: image `oneli-shell-2ccb7fe8.img`, release `7.3.0-rc6-dpdiag-iris2-g6ae444199945-dirty`, 400 modules, PID 1 guard included, plus the VA-API package `0.1.0+oneli6`. Rollback: `oneli-shell-afd7e99b.img`; its modules are still installed under their own release name.

## Results

| Test, 1080p60 synthetic clips unless noted | Result |
|---|---|
| H.264 direct V4L2, then reopened | 300/300 pictures bit exact, both |
| H.264 VA-API, film and game-stream clips | bit exact |
| HEVC Main 8-bit, direct, reopened, VA-API, two clips | 300/300 bit exact each |
| Firefox, decoder-owned buffers | 6/6 stills real, 57 of 300 frames dropped (135 in software) |
| Vivaldi | played on the chip, green about 1.24x - 30 against software |
| YouTube VP9 4K25, owner's browser | 275 decoder interrupts in 5 s, 0 of 838 dropped; not compared bit for bit |
| Moonlight H.264, own VA-API build | 739/739 pictures identical to software |
| Moonlight H.264, packaged, V4L2 | 26.1 of 26.3 FPS shown, clean by eye and one screenshot |
| Kernel log on iris2 | no GPU fault, unmap warning, GMU timeout or recovery during acceptance |

The test host delivered 25 to 36 FPS, so 60 FPS is **not** shown. No sustained run before the thermal review. One GPU hang on the older image (22 Dec, about 18:10) is unexplained and has not recurred.

[Full log of the day, failures included](oneli-iris-run-2026-12-22.md) · [Userspace](oneli-video-userspace.md) · [Open questions](../notes/iris-followups-2026-12-22.md)

## Select it

Run on the build host from this checkout, with the same inputs as the combined build. Without `options.sh` the default kernel is built, without Iris.

```bash
( set -e; export LC_ALL=C BASE=union TRIM=1; source tools/native-shell/iris/options.sh; bash tools/native-shell/build-combined.sh; python3 tools/native-shell/iris/check.py --archive "$HOME/oneli/shell/modules-7.3.0-rc6-dpdiag-iris2-g6ae444199945-dirty.tar" )
```

- Raise the number in `CONFIG_LOCALVERSION` for a new build. Modules are installed by release name, so a reused name replaces the working set.
- Install image and **full** module set together (`push-modules`), then `python3 tools/native-shell/iris/check.py --live`: one decoder, no encoder.
- `tools/native-shell/iris/compare-config OLD.img NEW.img` shows every setting that differs between two images.
- Firmware `vpu20_4v.mbn` comes from the phone's own modem_a. It is not in Git.

## What the options change

| Part | Reason |
|---|---|
| 0001 to 0004 | Diting and Zenfone SM8450 Iris2 work on Oneli's own memory region and firmware; encoder off |
| 0005 | Decode-order controls (Diting 0083). Without them VA-API lost the last pictures: 292 of 300 |
| `CONFIG_DMABUF_DEBUG=n` | With it on, drm/msm maps nothing for shared buffers and the GPU reads empty pictures. `DEBUG_KERNEL` stays on |

**For Astra:** the default build still has `DMABUF_DEBUG=y`. The fault is not specific to Iris; it affects any buffer the GPU imports from another driver. Turning it off by default is a separate decision and is not made here. Upstream: [drm/msm: DMABUF_DEBUG fixes](http://www.mail-archive.com/freedreno@lists.freedesktop.org/msg47617.html).

## Provenance

Built on cat5 at bbeecb84. This branch carries the same patches and options; the build script differs only in sorting the module stamp in byte order. The image was not rebuilt from this branch. Offline kernel evidence, source decisions and hashes of the first candidate: [previous revision](https://github.com/Drzet/razr2022_nuc/blob/58493955ce0952682d4f8a4f8016a7a93a568ce9/docs/handoffs/oneli-iris.md).
