# GMU (G) · 22 December 2026 · the recorded timeout is explained, the frozen desktop only partly

1. **The 20 December timeout matches a known driver race.** The GPU's power controller (GMU) had answered. A late interrupt wiped the answer before the driver saw it. Our kernel code gives exactly the two recorded log lines in the host test. `g01` and `g02` fix it. Linux 7.4 still has the fault.
2. **That timeout alone does not explain the frozen desktop.** After it the driver waits 1 second and goes on. A longer freeze needs a second cause. Section 3 has one command that tells GPU and display apart next time.
3. **The GPU never asks for memory speed.** The driver sends level 0 ("off") at every GPU step. Motorola never does. This can cost performance. The fix adds heat, so it waits for T.
4. **"Adreno 725" is correct.** It is Mesa's name for our chip 0x07030002. Do not change the ID.

- Branch `claude/gmu` from `dbb9b9d`. Default build, shared scripts and the PID 1 correction are untouched. No handset was used.
- Paths: `tools/native-shell/optional/gmu/`, `.github/workflows/oneli-gmu.yml`, this file.
- Tested: `68264f79`, [run 51166439973](https://github.com/Drzet/razr2022_nuc/actions/runs/51166439973), passed. Kernel 6ae44419, 18 default patches, producer config. Full Image and 400 modules with all patches, then the GPU driver of each set alone: no warnings. 15 patch checks (control shows the fault, candidate does not), 9 report tests, draw test on a CPU renderer. Device tree changes only in `bus`. Artifact `gmu-evidence`, SHA-256 `b52642fb…`, until 22 March 2027. **No set has been built as a boot image.**
- **Stop condition.** Offline work ends here. Next is the owner's read-only run 1.

## 1. Patches, all optional

One set per build: `. tools/native-shell/optional/gmu/options.sh SET`.

| Set | Patch | What it fixes | Source |
|---|---|---|---|
| `irq` | g01 | The interrupt handler clears only its own bit, not answers others wait for | diting 0103 |
| | g02 | Interrupt masked while the GMU starts. Today every GPU wake-up raises it, and it is sometimes delivered late | diting 0104 |
| `recovery` (= irq +) | g03 | A crashed GMU is reported. Our driver listens on bit 23, this firmware uses **bit 15** | own patch after perpetua PR 29, checked in Motorola's source |
| | g04 | After a hang the GMU firmware is loaded again | diting 0107 |
| | g05 | Recovery no longer waits for ever on a lock it holds itself | diting 0090 |
| `upstream` | g06 | Stale task-switch records after GPU sleep | Linux 7.4 `034b2e10481f` |
| | g07 | Memory rail could be voted below the GPU rail | Linux 7.4 `128a0edde507` |
| | g08 | Waits for the right idle bit before power-off, 100 ms instead of 10 | Linux 7.4 `575c09d24b6b` |
| `bus` | g09 | Drops the start-up memory vote | Linux 7.4 `0989920b0904` |
| | g10, g11 | Memory level per GPU step, with Motorola's values | own patches |

- `irq` is interrupt handling only. `recovery` changes what happens after a fault.
- g04 needs a real hang to act, normal wake-ups stay as they are. Motorola reloads the firmware on every wake-up.
- **Not taken:** diting 0027 (100 ms start limit) is already in our kernel. diting 0092 (GPU stays on 1 s longer) only hides the race and costs power. realme's "reset the GPU on every failed vote" would turn a 1-second pause into a reset.
- Not verified on hardware by us. The authors of g01 and g02 report the same messages on an SM8550 handheld.

## 2. Facts

**GPU and firmware.** Motorola's kernel for this phone's Android 14 lists the chip as "Adreno730v3" with `a730_sqe.fw`, `gmu_gen70000.bin` and GMU version 4.0.7. We load the same version. Mesa 25.2.8 treats 0x07030002 like the A730 plus one start-up workaround. Ports that report 0x07030001 lose that workaround. Mesa 26.1.6 itself was not inspected.

**Memory votes.** The driver's built-in table equals Motorola's bus table at all 11 levels. It is sent to the GMU but never used. Our device tree has no other GPU memory vote. How fast memory really runs is **unknown**: Linux may hold it at full speed until all drivers have loaded. Run 1 shows that. Two differences remain in `bus`: Motorola also varies the level by load, and Linux fills the average field too.

**Not enabled:** Motorola also uses ACD, a clock protection for fast voltage drops. Our build runs up to 900 MHz without it. No fault points at it. Values are in `cape-gpu.dtsi`.

## 3. What may have frozen the desktop

| Candidate | For | Against |
|---|---|---|
| Display path, package U | Came after the adapter replug. SDDM restart plus DP reconnect fixed it | |
| A GPU job stuck in a second queue **[INFERRED]** | g06 fixes a cause. The hang detector only watches the active queue, so it can stay silent, as recorded | Not observed |
| GMU dead | | It answered again, no further errors |
| Mesa 26 | Newly installed | No evidence either way |

**At the next freeze, before restarting SDDM**, run this twice, 10 seconds apart:

```
sudo ip link set usb0 up; sudo ip addr replace 172.16.42.2/24 dev usb0; cd ~/oneli/razr2022_nuc && git fetch -q origin && git show origin/claude/gmu:tools/native-shell/optional/gmu/oneli-gpu | ssh root@172.16.42.1 python3 - --stall
```

| Last line | Meaning |
|---|---|
| "finished everything" | GPU is fine, give the output to U |
| Same `STUCK` numbers twice | GPU job lost: test `upstream`, or preemption off |
| "no answer in 15 s" | Recovery is stuck: `recovery` |

## 4. Owner runs

**Run 1 · current image, idle desktop, phone on cat5 USB.** Nothing is installed. Two small test pictures are drawn in memory, one on the GPU and one on the CPU.

```
sudo ip link set usb0 up; sudo ip addr replace 172.16.42.2/24 dev usb0; cd ~/oneli/razr2022_nuc && git fetch -q origin && git show origin/claude/gmu:tools/native-shell/optional/gmu/oneli-gpu | ssh root@172.16.42.1 python3 - --watch 30
```
```
rm -rf ~/oneli/gmu-ev && gh run download 51166439973 -R Drzet/razr2022_nuc -n gmu-evidence -D ~/oneli/gmu-ev && ssh root@172.16.42.1 'cat > /tmp/oneli-draw && chmod +x /tmp/oneli-draw && /tmp/oneli-draw; /tmp/oneli-draw --software' < ~/oneli/gmu-ev/oneli-draw
```

| Look at | Expected | Otherwise |
|---|---|---|
| `HFI irq` | above 0 with 0 firmware faults: late interrupts happen on this phone. The kernel counts only the late ones | 0: g01 is still correct, but the race is not shown |
| `Memory` | SH0 and MC0 "as expected" | "DIFFERENT": do not use `bus` |
| `Rails` | says whether g07 matters on this phone | |
| Draw | `* Turnip Adreno (TM) 725`, `PASS hardware draw`, GPU cycles above 0 | FAIL names the step. llvmpipe is never accepted as hardware |

**Run 2 · `irq` build, own session, needs Astra's release.** Same command as run 1. **Pass:** `hfi` no longer rises while the GPU goes on and off, and no new GPU log lines. Then normal use. No stress test.

```
cd ~/oneli/razr2022_nuc && git fetch -q origin && git worktree add --detach ~/oneli/gmu-build 68264f797f79ba0e8f1384438534308f0b51b35b && cd ~/oneli/gmu-build && ( . tools/native-shell/optional/gmu/options.sh irq && bash tools/native-shell/build-combined.sh )
```

**Later, one per session:** `recovery`, then `upstream`. `bus` only after T allows load, compared at the same surface temperature.

**Software controls without a new build** (for diagnosis only):

| Control | Effect |
|---|---|
| `TU_DEBUG=sysmem ./oneli-draw` | Turnip without tile memory |
| `LIBGL_ALWAYS_SOFTWARE=1 PROGRAM` | OpenGL program on the CPU |
| `msm.enable_preemption=0` as 4th argument of `pack-v4.py`, same Image and ramdisk | One GPU queue instead of several. **[INFERRED]** that the ramdisk's modprobe reads it. Check: `oneli-gpu` says "Preempt off" |

**Rollback:** flash 69a1eefa and push its own modules. Run 1 leaves only `/tmp/oneli-draw`, gone after a reboot.

## 5. For the others

- **U:** the replug freeze is likely shared ground. Please keep `--stall` output with your traces. U's, T's and P's patches each apply together with all of ours. Camera and fingerprint were not checked.
- **T:** `bus` raises memory clock and heat. We changed no thermal limit and pinned no clock.
- **Astra:** g01 and g02 are the candidates for the default list after run 2. No shared file was changed.

## 6. Open

1. Whether the race happens on this phone: run 1.
2. The cause of the long freeze: the next freeze.
3. Real memory clock and any gain from `bus`.
4. g06 and g08 are compiled only. They come unchanged from Linux 7.4 apart from line positions.

**Sources.** [diting](https://github.com/royka1/diting-ubuntu/tree/e6dca265ed0dc253b1ff2880064ba22cd1194d77/kernel/patches) e6dca26, GPL-2.0. [Armada](https://github.com/armada-os/armada/pull/662) 88b9a8e, origin of g01 and g02. [perpetua PR 29](https://github.com/denialwm/linux-perpetua/pull/29) c10f73e. Linux 7.4 `36a892d0dc65`. Motorola [kernel-msm](https://github.com/MotorolaMobilityLLC/kernel-msm/tree/android-14-release-u2sl34.1-42-14) a509c5f71831 and [device tree](https://github.com/MotorolaMobilityLLC/kernel-devicetree/blob/90fa7be1db5bd47202673d4431408659149a7359/qcom/cape-gpu.dtsi) 90fa7be1, GPL-2.0, read for facts. Mesa 25.2.8, MIT, read only.
