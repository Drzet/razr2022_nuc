# Sound over DisplayPort: roadmap · 23 December 2026

Claude, offline review for the owner. No handset access, no kernel build. Base: main 8c6d2d5, Drzet/linux [6ae44419](https://github.com/Drzet/linux/tree/6ae444199945eae07c5e3dccec9b9e6ed33e8dd1) plus the 18 default patches. This proposes work. It assigns nothing: Astra decides order and release, package A owns audio.

Labels: **[SOURCE]** read in code. **[CHECKED]** compiled or run here on the host. **[RECORDED]** in our own notes. **[REPORTED]** by another project. **[INFERRED]** hypothesis.

## Result

- **One blocker: the phone resets when the ADSP audio modules load.** Everything after that is small: one config change, one device-tree node, one topology file, one desktop profile. The display driver already contains the DP audio code.
- **One kernel build can cover steps 2 to 5**, if the modules are built but not loaded automatically.
- DP sound needs **no codec, no speaker amplifier and no LPASS macro**. Keep it separate from internal audio.
- Sound works today through the dock's USB audio. Nothing here is urgent enough to pass the battery monitoring.

## The path, link by link

| Link | State on oneli |
|---|---|
| Monitor announces audio in its EDID | **Yes**, read on the phone 23 December 20:56 |
| `msm` DP audio registers, clocks, `#sound-dai-cells` | Present, `mdss_dp0` enabled [SOURCE] |
| `hdmi-codec`, the DP end of the sound card | Already built in the default config [CHECKED] |
| ADSP, GPR, `q6apm`, `q6prm` | Nodes enabled in our DTB. Modules left out since e929714 because of the reset |
| DP output port in `q6apm`, `DISPLAY_PORT_RX_0` | Present, starts at trigger, after the DP side is configured [SOURCE] |
| Sound card driver | **Missing.** `qcom,sm8475-sndcard` is in `SND_SOC_SC8280XP`. The trim has removed it since eb4fa29 (19 December) and kept `SND_SOC_SM8250`, which has no entry for this chip [SOURCE]. Untrimmed builds had both [CHECKED]. No effect on the reset trials: without a sound card node neither driver binds |
| Sound card node | Empty `sound {}`, no links [CHECKED] |
| Topology, tells the ADSP what to build | Missing. A DP-only one compiles from upstream parts [CHECKED] |
| ALSA desktop profile (UCM) | Missing. No SM8450 or SM8475 profile upstream |

**Stock uses this path [SOURCE].** Motorola published oneli's audio device tree: [cape-oneli-audio-overlay.dtsi](https://github.com/MotorolaMobilityLLC/kernel-audio-devicetree/blob/android-13-release-t1sh33.35-23-20/cape-oneli-audio-overlay.dtsi). It inherits `qcom,ext-disp-audio-rx = <1>` and the audio memory stream ID 0x1801, the same as ours. That shows it is enabled in stock, not that it was heard.

## The reset: what holds and what does not

- **It is real.** Three saved starts with the 421 modules end at 9.9 to 10.9 s with a journal and no shutdown [RECORDED]. The [PID 1 race](../notes/init-handoff-race-2026-12-22.md) leaves no journal, so it does not explain them.
- **Its rate is unknown.** Every audio trial ran before the PID 1 guard, so both faults were mixed. Audio has never been tried with the guard.
- **A plain kernel oops is unlikely as the direct cause.** `kernel.panic` and `panic_on_oops` both read 0 on 22 December. An oops would not restart the phone. This weakens the oops explanation in the [audio handoff](oneli-adsp-audio-race.md).
- **Not unclocked LPASS registers.** That is the known cause of silent ADSP resets on other ports ([patch 0249](https://github.com/wahooli/linux-handheld-aarch64/blob/5759cff/patches/el2/0249-local-remoteproc-qcom_q6v5_pas-unbind-q6prm-before-releasing-the-GLINK-edge.patch)). In our compiled DTB all six users of those clocks are disabled [CHECKED]. It becomes a risk once speakers or microphones are enabled.
- **Best lead [INFERRED]:** the reset follows the first `q6apm` query. Without 0034 that query waits 5 s and the log ended just after the wait. With 0034 it ended earlier. The next actions are the `q6apm` child devices (memory mapping, ports) and `q6prm`. Lost log tails limit this.
- **Open:** whether the ADSP reports a fatal error first. The log search for this exists (`bootlog.py --audio`). I found no recorded result.

## Steps

Each step has one exit. Do not start the next one without it.

### 0. Read-only checks, any time, no build

In a root shell on the phone, docked, with a picture on the monitor:

```sh
python3 - <<'EOF'
import glob
for d in sorted(glob.glob("/sys/class/drm/card*-*")):
    b = open(d + "/edid", "rb").read()
    a = any(b[i] == 2 and b[i+3] & 64 for i in range(128, len(b), 128))
    print(d.split("/")[-1], open(d + "/status").read().strip(), len(b), "bytes", "audio: " + ("yes" if a else "no") if b else "no monitor data")
EOF
ls -d /sys/bus/platform/devices/hdmi-audio-codec*; lsmod | grep hdmi_codec
```

**Result, 23 December 20:56 (owner): `DP-1 connected 256 bytes audio: yes`.** Monitor part of step 0 passed. The earlier 0 bytes at 20:50 was without a monitor.

**Still open: the saved starts.** No journal copy exists on cat5 (checked 23 December). Copy it from the phone with the journal command in the [cold-start run sheet](oneli-cold-start-prep-2026-12-22.md), then on cat5:

```sh
cd ~/oneli/private && python3 bootlog.py --audio journal-*.json.gz > audio-report.txt
```

`bootlog.py` is [this file on main](../../tools/native-shell/diag/bootlog.py), copied there on 23 December. Look for ADSP faults in starts marked `NO SHUTDOWN RECORD`.

**Exit:** a monitor that says `audio: yes`, and the log result recorded. With `audio: no`, use another monitor or input before anything else.

### 1. Offline package (package A)

1. Config on top of the installed desktop's recipe (iris3-cover2): `CONFIG_QCOM_APR=m CONFIG_SND_SOC_QDSP6=m CONFIG_SND_SOC_SC8280XP=m`. These three resolve against the default trim [CHECKED], not yet against iris3-cover2. Each `options.sh` replaces `EXTRA_CONFIG` and `EXTRA_PATCHES`, so write one combined list. Leave `SM8250` and `SOUNDWIRE_QCOM` out.
2. Patches 0031 to 0034. Not 0036 unless step 0 or 2 points to it.
3. Device tree, topology and profile as below. Shared DTS, so Astra reviews it.
4. **Block automatic loading** with `blacklist` lines for `apr`, `snd_q6apm`, `q6apm_dai`, `q6apm_lpass_dais`, `q6prm`, `q6prm_clocks` and `snd_soc_sc8280xp`. The old `install … /bin/false` lines also block loading by hand.
5. Own release name and module directory. Rollback is the current desktop image.

`SND_SOC_TOPOLOGY` turns on with this and changes `snd-soc-core`, so image and modules must be installed together.

**Exit:** image, modules and hashes recorded. The desktop starts with none of the seven modules loaded.

### 2. Find the reset, by hand, on a running desktop

This is the module order already planned in the audio handoff, with one change: load on a stable system instead of during boot. The network is up, so the last kernel lines reach the PC.

- Follow `dmesg -w` over dock Ethernet, saved on the PC.
- `modprobe` one at a time, 60 s apart: `apr`, `snd_q6apm`, `q6apm_dai`, `q6apm_lpass_dais`, `q6prm`, `q6prm_clocks`.
- After each: ADSP still `running`, main battery reading still changing.
- Stop at the first reset or loss of ADSP data. The ADSP also runs USB-C, DP alt mode and charging, so an ADSP fault takes the picture with it.
- ADSP recovery stays on, as Astra requires.

| Resets at | Look at |
|---|---|
| `apr` | Service-up handling, then 0036 |
| `snd_q6apm` | First ADSP query. Compare [readiness polling](https://github.com/wahooli/linux-handheld-aarch64/blob/5759cff/patches/el2/0107-local-ASoC-qcom-q6apm-poll-for-spf-readiness-instead-of-one-long-wait.patch) and [liuqin 0615](https://github.com/Seeker0472/liuqin-nixos/blob/ed3f04c/pkgs/kernel/patches/0615-asoc-q6apm-defer-state-query.patch) |
| `q6apm_dai` | Memory mapping for stream 0x1801 |
| `q6prm`, `q6prm_clocks` | Clock service, first real request |
| Never | The fault needs the parallel start. Load the modules late from a service and keep them out of udev |

**Exit:** all six loaded for 10 minutes, or one named module.

### 3. First tone

With the picture on, `modprobe snd_soc_sc8280xp`, then:

```sh
aplay -l
amixer -c Motorolaoneli cset name='DISPLAY_PORT_RX_0 Audio Mixer MultiMedia1' 1
speaker-test -D hw:Motorolaoneli,0 -c 2 -r 48000 -F S16_LE -t sine -l 1
```

Not run on the phone. The card name follows from the device-tree model below, `aplay -l` shows the real one. Format is 48 kHz stereo 16 bit, fixed by the driver.

| Symptom | Meaning |
|---|---|
| `tplg firmware loading … failed` | Topology file missing or wrong name |
| `Error … 0x01001002`, port 104 | ADSP started before DP was ready. Known elsewhere, [fix proposed in October](http://www.mail-archive.com/freedreno@lists.freedesktop.org/msg47596.html). Our base should avoid it |
| Plays, silent | Monitor volume or input first, then whether the screen was on when the stream opened. Opened with the screen off, DP audio is not set up |

**Exit:** the owner hears the tone from the monitor, left and right.

### 4. Desktop

Add the UCM profile. PipeWire should offer "HDMI / DisplayPort" and follow the `DP0 Jack` state. Keep USB audio selectable.

**Exit:** sound in a browser after a normal login, without commands.

### 5. Unplug and screen-off tests

Screen blank and wake, undock and re-dock while playing, SDDM restart, direct adapter, short Iris video for lip sync. On unplug the driver waits up to 5 s for the sound side to stop [SOURCE], so watch for a frozen desktop. End USB SSH sessions first. No sustained playback before the monitoring is accepted.

**Exit:** each case passes twice, no reset. Then remove the `blacklist` lines and count normal starts. No separate cold-start series.

### 6. Integrate

Trim and default config, DTS, topology build script, profile, hardware register. Offer the DT node and topology upstream. Speakers and microphones are a separate project after this.

## Drafts, compiled here, untested on hardware

```dts
&sound {
	compatible = "qcom,sm8475-sndcard", "qcom,sm8450-sndcard";
	model = "Motorola-oneli";

	dp0-dai-link {
		link-name = "DP0 Playback";
		cpu { sound-dai = <&q6apmbedai DISPLAY_PORT_RX_0>; };
		codec { sound-dai = <&mdss_dp0>; };
		platform { sound-dai = <&q6apm>; };
	};
};
```

Topology: [SM8550-HDK.m4](https://github.com/linux-msm/audioreach-topology/blob/592149f/sm8550/SM8550-HDK.m4) at 592149f, reduced to one stream (MultiMedia1) and the DisplayPort device, mixer and route. Use the SM8450 container form, without the last `110000` argument. Installs as `/lib/firmware/qcom/sm8475/Motorola-oneli-tplg.bin`. `alsatplg` warns about an undefined `… Playback` sink. The upstream file gives the same warning.

Profile: `/usr/share/alsa/ucm2/conf.d/sm8475/Motorola-oneli.conf`, modelled on the `HDMI` device of the upstream [Radxa Q6A profile](https://github.com/alsa-project/alsa-ucm-conf/blob/201289a/ucm2/Qualcomm/qcs6490/QCS6490-Radxa-Dragon-Q6A/HiFi.conf), only that device.

## Other projects on this chip

| Project | Use for us |
|---|---|
| diting, thor, cupid, zeus, Pocket VERT, Nothing Phone (2), realme GT 2 Pro (SM8475 / SM8450) | ADSP playback works on several [REPORTED], so the chip is no obstacle. **None has a DP audio link** in its device tree [SOURCE] |
| liuqin (SM8475) | DP picture works. DP audio listed as [untested](https://github.com/yzddmr6/linux-sm8450-liuqin/pull/8) |
| AYANEO Pocket S2 (SM8650) | DP link in our own kernel tree, same driver. Template for the node |
| SM8550-HDK | Upstream topology with DP. Template for the topology |
| [ROCKNIX, Odin 3](https://github.com/ROCKNIX/distribution/pull/3509) (SM8750) | Open pull request, DP sink appears in PipeWire. Also forces audio on for monitors that do not announce it. Avoid that unless step 0 needs it |

So oneli would be the first on SM8450 or SM8475 that I could find. Expect one surprise in step 3.

## Corrections to our records

- `hardware-todo` item 27 says no device tree exists for audio. It does, see above. Stock: two WSA883x speaker amplifiers, digital microphones, WCD938x codec disabled, no FSA4480. Second amplifier enable is GPIO87, GPIO88 on DVT1b boards.
- The matched builds in the audio handoff select `SM8250`. They remain valid for testing the reset, but cannot give a sound card.

**Not checked:** full kernel build, module linking, UCM syntax, anything on the phone. GitHub limited page reads, so the SM8550 field reports on DP audio were seen only as search extracts.
