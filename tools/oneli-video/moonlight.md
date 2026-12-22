# Subsequent Moonlight comparison (pending owner stream)

Only after direct/VA-API and browser qualification. Use the already paired owner
host, same network, same monitor mode, H.264 SDR 1920x1080 60 FPS, identical
bitrate and host scene for both runs. Do not create a new pair or change the
host. In Moonlight's settings compare automatic/forced hardware with explicitly
forced software decoding. Enable the client statistics overlay and retain its
decoder identification, incoming/rendered FPS, network dropped frames,
decode latency, render latency and network latency for each mode. One short
sample per mode; stop if battery temperature rises. Do not infer latency from
FFmpeg throughput. The actual Moonlight build, available decode backend, stream
host, network and overlay evidence are external prerequisites. A VA-API driver
advertising H.264 does not establish Moonlight's backend selection.
