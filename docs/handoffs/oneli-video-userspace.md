# Video userspace · 22 December 2026 · qualified on the handset

Package `libva-v4l2-stateful 0.1.0+oneli6` is installed on the working desktop. It lets VA-API programs use the Iris decoder. H.264 and HEVC 8-bit are bit exact against software; results are in the [Iris handoff](oneli-iris.md). Build, tests and limits: [kit README](../../tools/oneli-video/README.md).

## Changes since the offline candidate (oneli1)

| Patch | Fault seen on the phone | After |
|---|---|---|
| 0004, as many CAPTURE buffers as surfaces | VA-API stopped after 295 of 300 pictures | 300 of 300 |
| 0005, surface-owned buffers by default | Firefox and Moonlight showed empty green pictures | real pictures. The kernel cause is fixed separately (`DMABUF_DEBUG`), so this is now a second safeguard; `V4L2VA_OWN_BUFFERS=0` turns it off |
| 0006, H.264 level, failed pictures reported | 1080p with one reference frame was labelled level 2.2; the firmware rejected it | accepted |
| 0007, `V4L2VA_DUMP=<directory>` | needed to compare a live stream picture by picture | off unless set. The files hold the stream content: keep them private |
| 0008, four-byte start codes | many pictures of a multi-slice game stream failed | 739 of 739 identical in a live stream |

0006 to 0008 concern the bridge itself and may help other boards. Not sent upstream.

## Scope

- 8-bit NV12 only. Profiles H.264, HEVC Main and VP9 profile 0. VP9 is seen working, not compared bit for bit.
- The packaged moonlight-qt 6.2.0-1 has no VA-API and reaches the decoder directly over V4L2. It needs a kernel with `DMABUF_DEBUG` off. `moonlight-build` makes a VA-API version.
- Nothing is changed system-wide in the browsers. The test profiles are thrown away.
- The installed oneli6 was built on the phone. The same patches also build from a clean checkout: [run 51170788344](https://github.com/Drzet/razr2022_nuc/actions/runs/51170788344), artifact 17596080516, SHA-256 `ae579fe000f38dade87b177f672351ddbd0b753d10efc9c8fa5ae9c14fa52557`. That build was not installed on the phone.

Offline evidence and hashes of oneli1: [previous revision](https://github.com/Drzet/razr2022_nuc/blob/58493955ce0952682d4f8a4f8016a7a93a568ce9/docs/handoffs/oneli-video-userspace.md).
