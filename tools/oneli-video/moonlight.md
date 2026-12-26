# Moonlight

Qualified on the handset for H.264 pictures, not for 60 FPS or delay: the test host delivered 25 to 36 FPS. [Results](https://github.com/Drzet/razr2022_nuc/blob/0ddc7bea11debfcbc19d8a4697075128ef4b45fd/docs/handoffs/oneli-iris.md).

| Build | Route to the chip | Needs |
|---|---|---|
| packaged moonlight-qt 6.2.0-1 | V4L2, `h264_v4l2m2m` / `hevc_v4l2m2m` | kernel with `DMABUF_DEBUG` off |
| `moonlight-build`, same version with VA-API, in `~/moonlight-va` | VA-API package, `V4L2VA_*` options work | package oneli6 |

## Prepared: 1080p60 and delay with Lynx

On the docked phone, in a desktop terminal, with Sunshine running on the host:

    tools/oneli-video/qualify-stream PIN ADDRESS [APP]

H.264 and HEVC, each on the chip over V4L2, on the chip over VA-API and on the CPU, 30 s per run at the same bit rate. It reports arrival, loss, host, network, decode, queue and draw times and counts graphics faults. It checks that the stream really used the requested codec. It measures delay inside the phone and Moonlight's network figure, not key press to picture.

## Other tools

- `stream-host`: Sunshine on a stand-in PC with software encoding. `stream-host stop` removes its firewall rule.
- `cable-link`: direct network cable between that PC and the dock.
- `moonlight-stream`: one short run, chip against CPU. `stream-verify` compares every decoded picture with software when `V4L2VA_DUMP` was set. `stream-dissect` finds which header change makes a failing stream decode.

Recorded streams show whatever was on the host's screen. Keep them out of Git.
