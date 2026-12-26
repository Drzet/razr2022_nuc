# First sound over DisplayPort: one run

Queue `e55986a1`, item 2. Branch `claude/dp-sound`, on `claude/inner-touch` `78eab332`. Script and tests: `tools/native-shell/optional/dp-sound/`.

**Corrected on 26 December, still not run:** the player now fills the buffers before it starts, because the loudspeaker runs that started first failed. Its modules include `sound/0002` and `0003`. On `margay2` the sound card is built in and `try-sound dp` replaces this run, see [oneli-sound](oneli-sound.md). This one is for in3 only.

**State, 25 December: written and tested with stand-ins and in QEMU. Not run on the phone. It waits for in3 to be installed, and refuses until then.**

in3's RAM start of about 19:00 did not pass, the screen stayed dark (`858fb88`). The cause is not known. From the source the audio additions are an unlikely one: the new `sound` node has no driver in in3, and the kernel does not order other devices by it (`sound-dai` is not followed in `drivers/of/property.c`). That does not rule them out, the comparison of the logs has to. If in3 is replaced by a kernel with another name, `in3_runs` in the script has to follow.

## For the owner

Only after `install-in3 go` has ended with "in3 is installed and checked". Phone in the dock, monitor on, dock on the network, USB sound connected as usual. About 15 minutes, a question near the end needs you at the monitor.

`tools/native-shell/optional/dp-sound/dp-sound go`

The script asks for four things: work saved and monitor volume at about a quarter, Enter for the tone, what was heard, Enter for the restart. After the restart: log in, play something over the USB sound, answer. If the phone does not come back by itself: restart it in the dock, then `dp-sound collect`.

## What it does

| Step | Loaded | Counts as done when |
|---|---|---|
| 1 | what the audio modules need from in3's own modules | all loaded |
| 2 | `apr` | the audio service is announced |
| 3 | `snd-q6dsp-common` | loaded |
| 4 | `snd-q6apm` | bound, the ADSP answered |
| 5 | `q6apm-dai` | memory stream has its driver |
| 6 | `q6apm-lpass-dais` | ports have their driver |
| 7, 8 | `snd-soc-qcom-common`, `snd-soc-qcom-sdw` | loaded |
| 9 | `snd-soc-sc8280xp`, with the topology | card with an output is there, marked for the desktop to ignore |
| 10 | one tone: 440 Hz left, then 660 Hz right, 2.5 s each, a tenth of full scale | the owner heard both |

- After every step 60 s with the checks and stop rules of the probe. From step 9 also: no program has the new card open, the other sound cards and PipeWire's outputs are unchanged. The first step that fails is named, no later one is done.
- Before step 1: in3 installed and running, `boot_a`, kernel and every module by content, modules built from that very kernel folder, monitor connected with its picture on and sound in its EDID. If cat5 does not reach the phone at `root@192.168.3.111`, it stops there (`DOCK=root@ADDRESS` for another one).
- Nothing in `/lib`, `/etc` or `boot_a`. Modules, topology, udev rule and one systemd addition are in `/run`. The addition stops ALSA from saving the new card's volume at this one shutdown.
- The firmware path is changed only while the card loads (up to about 20 s). The temporary folder has links to everything in the present one, so Wi-Fi and Bluetooth still find theirs. Then the old path is put back and compared.

## Decisions

- **0034: the upstream text is taken** (Mohit Sharma, 22 October 2026, `2142eac` in kernel-topics 2092). It applies to the base, 0035 applies on top. For the ADSP's services it does the same as ours. The difference: for old APR services it keeps the old order, ours changed that too. It is in this folder, `patches/0034` is unchanged because the probe's pinned hash needs it.
- **`q6prm` and `q6prm-clocks` are left out.** DisplayPort uses none of their clocks [SOURCE]. Two steps fewer that can fail. They are needed for speakers and microphones.
- **Own tone player** (`tone.c`, static, built on cat5): the repository does not show that `aplay` is on the phone, and Debian is not to be changed.
- **Topology** `Motorola-oneli-tplg.bin`: DisplayPort only, source `oneli.m4`, pinned by hash, rebuilt byte for byte from audioreach-topology 592149f. cat5 needs no `alsatplg`.

## Found in the simulation, matters for the desktop later

1. **The driver can block itself for 5 s and then fail** [CHECKED in QEMU, not seen on the phone]. It starts the DisplayPort graph only at the trigger, holding the stream's lock. If the ADSP gives a buffer back before that, the thread that handles its answers waits for the same lock, and the answer to the start is not read. Message: `CMD timeout for [1001002]`, then error -110. Whether the real ADSP gives buffers back that early is not known. The tone avoids it by starting before it hands over sound. PipeWire and `aplay` normally fill the buffer first, so **a passed run does not show that the desktop is free of this**.
2. **If the ADSP refuses to open a graph, the driver goes on.** The tone then seems to play and nothing is heard. Only the kernel log tells. The script reads it and names it as a refusal, not as a quiet monitor.

## Tests

- `simulation/run`: the eight real modules, the real topology and the real tone in QEMU (arm64, IOMMU, lock checking) against a simulated ADSP that reads the sound through the IOMMU. Card `Motorolaoneli` appears, the ADSP is given left, then right, never both. Also: buffers back early, open refused, start refused, no buffer comes back, topology missing, topology cut. No kernel fault, no lock warning.
- `KERNEL=folder test-dp-sound`: 56 stand-in phones, phone side run for real. All cases of the probe, plus: card does not appear, topology refused or not found, tone runs but is not heard, heard on the wrong side, tone does not play, ADSP refuses, screen dark, the desktop takes the card, USB sound disappears.
- Modules without a warning with gcc 13 and with gcc 14 and the desktop configuration.

**Not covered by any test:** the real ADSP's answer to this topology, the real DisplayPort link, PipeWire itself, a restart in the dock.

## Afterwards

Loading at boot, desktop profile and unplugging while playing need a new decision. Point 1 above belongs to it.
