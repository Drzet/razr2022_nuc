# oneli native Linux: status (19 Dec 2026, 23:15)

Repo `Drzet/razr2022_nuc`, branch `claude/native-shell` (code last changed in 40d2d44; later commits are docs only) (kernel changes are patch files in `tools/native-shell/patches`; owner builds and flashes on Lynx). Historical detail: `claude/notes` notes (h)–(o). Read this doc first after any context compaction.

## Working rules (owner)
- Owner builds, flashes, tests; Claude codes. One build per batch, no interim flashes. Look for existing fixes before guessing; no workarounds where a real fix is possible; isolate by build/variable, not by theory.
- Never push to `main`; `claude/*` branches only; `main` via PRs the owner merges (PR #17 merged 19 Dec; old branches archived as `archive/*` tags).
- Never publish Motorola firmware or private identifiers (serial, IMEI, Wi-Fi/BT MACs). Locally administered BT address 02:0E:11:00:00:B7 is fine.
- Never write the bootloader chain (xbl, abl, tz, hyp, devcfg, …) or per-device partitions (modemst1/2, fsc, persist, prodpersist, utags/utagsBackup, hw, devinfo); backups on Lynx `~/oneli/backup` (private). **Do not change the sde GPT layout** (three layouts were rejected); A/B attribute bits are fine.
- Always give full commands (`cd ~/oneli/razr2022_nuc && …`). Owner is a night owl: do not end sessions by clock.

## Current state (verified on the phone, 19 Dec evening)
**Running now:** image `~/oneli/shell/oneli-shell-923cfdfe.img` (built 19 Dec 22:40 from 40d2d44, lab build: USB root console + ramdisk SSH), kernel `7.3.0-rc6-dpdiag-g6ae444199945-dirty`, full module set pushed (421 modules, id `1ff526b58aac5fa25e9c9decc755ae7c`, phone stamp matches).

**Built-in Wi-Fi works (lab, 20 Dec, PR #19 by Kot, docs only):** WCN6855 `ath11k_pci` as `wlp1s0`. Profile B: linux-firmware NFA765 `amss.bin` + `m3.bin` (WLAN.HSP.1.1-04685) plus the owner-local Motorola board/regulatory files, staged in `/etc/oneli/wifi-b` and selected via `firmware_class.path`. The system `board-2.bin` bundle must be moved aside; with it, only 2.4 GHz is found. `ath11k_pci` alias blacklisted; `oneli-wifi-b.service` loads `qrtr_mhi` + `ath11k_pci` after udev, before NetworkManager, with a dock wait (≤10 s for hub 35d6:2510 + dock NIC). Wi-Fi, dock Ethernet and the BT keyboard all worked together on the final docked boot; one intermediate BT failure is unexplained. The setup is now reproducible with `tools/native-shell/deb-wifi-b` (one unit, no dock MAC: the dock wait accepts any `enx*` NIC). The phone keeps Kot's original unit plus its drop-ins, which work the same way. Open: oneli-up's firmware sync puts `board-2.bin` back on every boot (the unit moves it aside each time); exclude it in the ramdisk later. The Motorola board file can't be shipped, so a release needs an install-time copy from the device.

**Not working / not enabled:** internal panel and touch, audio over DP, cameras, modem, sensors, hardware video decode, volume-up, suspend, mDNS, 4-lane DP, the USB-C→DP adapter. Untested: the USB Wi-Fi stick radio. Details are under "Open questions / deferred".

**Debian 13 + KDE Plasma (Wayland, SDDM, user `zet`)** on `userdata` (sde31, ext4 `oneli-linux`, 220 GiB), external monitor through a USB-C dock (DP alt mode pin D, 2 lanes HBR2, up to 2560x1440@60 via the dock's HDMI), Adreno 730 accelerated (freedreno FD725). Android removed, partition table stock.

Boot: `boot_a` (Android boot image v4, ~47 MiB of 96 MiB) → ramdisk `init.c` → `rc.local` → `oneli-up` (strictly sequential): USB gadget → UFS → mount `modem_a` firmware (ro) → mount Debian → DSPs (ADSP/CDSP/SLPI) → battery manager → charging-mode check → **Bluetooth (hci_uart, waits for "QCA setup on UART is completed")** → `dp-up` (USB-C/UCSI, display, GPU, dock NICs) → sync modules/firmware → **handoff PID 1 to Debian systemd**. Opt-outs: `oneli.shell` (cmdline) or `/etc/oneli/no-systemd`.

Kernel = `build-combined.sh` default: Drzet/linux 6ae44419 + patches 0010 0011 0012 0013 0005 0008 0014 0018 0020 0021 0019 0022 0023 0024 0026 0027 0028; config `BASE=union` (arm64 defconfig limited to ARCH_QCOM + `configs/oneli-desktop.config` + producer settings) + `configs/oneli-trim.config` last (`TRIM=0` = full set).

What works:
- Dock: hot-plug, undock/re-dock (in session: 0022 link-status BAD → compositor retrains; at the login screen: `deb-greeter-replug` restarts SDDM, the greeter exits when its last screen goes), dock power pulled/restored, monitor plugged later.
- USB 3 (5 Gb/s) behind the dock; 0026 starts the USB host only after the dock entered DP alt mode (the dock restarts its hub then). Ethernet (RTL8153, NetworkManager, DHCP reservation 192.168.3.111), USB storage incl. exFAT/NTFS, USB audio/HID.
- Bluetooth (WCN6855 over UART20, keyboard works at the login screen).
- Power key: KDE dialog in session; logind ignores short presses, 5 s long press powers off (`deb-powerkey`); 0028 drops a lone release in the first 30 s after probe (phantom press).
- **Charging mode**: shutdown in the dock → charger restarts the phone with `androidboot.mode=charger` (/proc/bootconfig, 0024) → `oneli-charger` (battery on the internal screen, USB gadget stays); power key press+release → **Linux starts in place** (fe449e6: no reboot, ADSP keeps its USB-C link); charger removed ~15 s → power off.
- A/B: `oneli-ab-successful.service` marks boot_a successful each boot.
- Kernel modules: boot image carries only the boot subset; `push-modules` (Lynx) installs the full set; `oneli-up` keeps it while the build id matches (`/etc/oneli-modules.md5` in the ramdisk, md5 over all module files), else replaces it with the boot subset. Kernel modprobe path reset to `/sbin/modprobe` at handoff (c84c920).
- SSH: keys only, `ssh root@192.168.3.111` (dock Ethernet) or `ssh root@172.16.42.1` (phone on Lynx USB). Lab builds also have a root shell on USB serial (ttyGS0) and passwordless SSH in the ramdisk; `RELEASE=1` builds have neither.

Debian-side config installed (scripts in `tools/native-shell/`): `deb-bt-late` (blacklist hci_uart/btqca so udev never starts BT in parallel; timer `OnStartupSec=40s` as fallback when `/etc/oneli/bt-late` exists), `deb-powerkey`, `deb-greeter-replug`, systemd-networkd-wait-online masked, sleep targets masked, SDDM Wayland greeter + wait-for-DP drop-in, non-free-firmware enabled with firmware-realtek + firmware-atheros.

Lab diagnostics (off by default): `/etc/oneli/ucsi-debug` (oneli-ucsi tracing), `/etc/oneli/ramdisk-log` (ramdisk kmsg to `/var/log/oneli-ramdisk/kmsg.N`, synced 0.5 s; stops at handoff, the journal is RAM-only until ~9 s later).

## Next (in order)
1. **Clean lab build is installed and running** (19 Dec 22:40 build of 40d2d44, image `oneli-shell-923cfdfe.img`, module id 1ff526b5…, 421 modules: trim config, rtw88, 0029 dropped, debug opt-in). The Archer T3U Plus was checked without the stick: `rtw88_8822bu` has alias `usb:v2357p012D`, the dependency chain is complete, and `rtw88/rtw8822b_fw.bin` is present. Still to do: a radio test once the owner has the stick, then the longer test phase.
2. After the test phase: alpha1 — `RELEASE=1` build, final test round (boot, charging mode → key, re-dock at login and in session, BT keyboard, USB stick, Wi-Fi stick), update `docs/releases/oneli-linux-alpha1.md` (known issues changed a lot on 19 Dec), firmware check before anything public (GPU/BT firmware in the ramdisk must match linux-firmware), tag on the built commit (owner pushes tags).
3. **Repo tidy-up before alpha1 (the repo is already public; visitors will arrive with the release):**
   - a front-page README for newcomers: what works, hardware needed (dock), how to install, risks, recovery, links to the release notes;
   - **no LICENSE file yet:** the owner picks one (kernel patches are GPL-2.0 anyway);
   - strip the old multi-agent process language (rounds, assignments, Astra/Sol reviews) from the current docs, or label it clearly as history;
   - decide on the files the housekeeping agent was unsure about (WORKFLOW.md, the dated Oct evidence files, docs/archive, docs/handoffs);
   - check for stale links inside docs/history;
   - check that README, STATUS and NEXT_TASKS agree with native-status;
   - privacy scan of all history: on 19 Dec, serial and Wi-Fi MAC patterns were found in 0 commits on all branches; the owner should also grep for the IMEI and the real BT MAC (Claude doesn't have them);
   - no firmware blobs in the tree or its history.
   - Done 19 Dec 23:00: PR #17 merged; 46 branches archived as `archive/*` tags. Full history scanned: 0 Luhn-valid IMEI-shaped numbers. The only real MAC found is the dock's Realtek NIC (00:e0:4c:…, in note i), which is not the phone; redact it in the tree, no history rewrite needed.
   - 23:05: the six `razr/oneli-dp-*` branches archived too, housekeeping branch deleted. Remote now: main, claude/native-shell, claude/notes, docs/oneli-hardware-status-2026-12-19 (PR #16, open, decide during tidy-up).
4. Decide whether to keep 0027 (debounce retry, harmless) in the release.

## Open questions / deferred
- **Why Bluetooth start-up during the parallel Debian boot reset the phone.** Solved by ordering (BT in the ramdisk before dp-up); the collision partner is unknown. Lead: the WCN6855 Wi-Fi PCIe controller (1c00000.pcie, same chip and power unit) probes just before the handoff. WCN6855 PMU node is copied from sm8450-hdk (GPIO 80/81/82/204, rails s10b/s11b/s12b/s2e/s1c/l7e).
  - 19 Dec 22:45 findings (current build, clean boot): `pci_pwrctrl_pwrseq` is autoloaded by udev in Debian (the ramdisk never loads it). In the kernel log, the PCIe0 probe defers twice (13.19, 13.24), then reports `PCIe Gen.2 x1 link up` at 13.536, and the WCN6855 Wi-Fi function enumerates as `17cb:1103`. ath11k is not loaded, so the Wi-Fi half is powered and linked but idle. The BT setup started at 12.79. Timestamps carry ~12.7 s offset (kernel cmdline line at 12.73), so use gaps only. The same log shows duplicate parallel `hci_uart` loads failing with `Unknown symbol qca_*` (hci_uart before btqca), then succeeding.
  - **Next check:** `journalctl -b -k -o short-monotonic | grep -E "QCA setup on UART|Bluetooth: hci0: QCA|pwrseq|pwrctrl|link up"`. If "QCA setup … completed" comes **before** 13.536, the PCIe/pwrseq-collision hypothesis stands; test it by loading hci_uart and pci-pwrctrl-pwrseq in parallel on purpose (lab). If it comes **after**, BT and the link-up overlapped harmlessly, and the next suspect is **two parallel hci_uart loads** fighting over UART20 and the shared PMU.
  - Separate small item: find out what loads modules twice in parallel (the same `Unknown symbol` pattern was seen with msm, ax88179 and ufs_qcom).
- **Hard reset on 20 Dec, 13:14:44, after 14.5 h uptime.** It happened when the owner moved the phone from Lynx USB (gadget, with an active WSL ssh session over 172.16.42.1) to the dock (host). No kernel message preceded it: the last kernel line was the undock at 13:04:03, and pstore is empty. The same transition at 12:59 survived; it had only had a ping before it, not an active session. Times were derived from the journal (mono 52264.5 = 13:14:35.7).
  - **Hypothesis:** the device→host role switch (dwc3) while the gadget (NCM) carries traffic.
  - **Test:** move Lynx→dock 3× with no session and 3× with an active session running a continuous stream.
  - **Reproduced 20 Dec, 13:27:30:** Lynx→dock with `journalctl -f` running over USB gave a reset (2/2 with an active session). The phone then looped about 4× in the dock before it stabilised by itself. None of the loop boots reached the journal (only -1 and 0 are listed), so they died in the ramdisk or before the journal flush. Comparison at 13:34: 3× dock→Lynx→dock with **no session** (only Windows background traffic) were all clean. So the score is **active USB session 2/2 reset, no session 0/3**. Still unknown: whether the reset happens at the **unplug from Lynx** (gadget disconnect under traffic) or at the **dock plug** (role switch). 13:42 isolation test: the session was streaming and the phone was unplugged from Lynx; it **survived** 30 s undocked. The **reset came at the dock plug**. So the gadget disconnect under traffic leaves some state behind, and the following device→host role switch (UCSI → 0026 → usb_role_switch → dwc3 host/xHCI init) resets the SoC. Without traffic the same switch is clean. 13:48: after the session ended client-side, the phone still held the old sshd connection, ESTABLISHED with **Send-Q 44980 bytes** (sshd retransmitting over usb0). After killing that session, docking was clean.
  - **Score: dangling gadget connection with queued data 3/3 reset; no data 0/4 clean.** Strongly supported, not proven; a fix that removes the reset is the proof.
  - **Fix direction (kernel):** before a device→host role switch, quiesce the gadget: soft-disconnect, dequeue pending NCM requests, stop the UDC. Look first for upstream dwc3 role-switch fixes for pending requests.
  - **Upstream b2fdb6d0** ("usb: dwc3: fix use of destroyed dwc->connect_mutex on gadget exit", Fixes 1ff77cbefe5a "fix IRQ storm on invalid event buffer count"): checked 20 Dec. Our base 6ae4441999 does **not** have it (connect_mutex is still initialised in gadget init at gadget.c:4882 and destroyed at :4980), but pullup already takes connect_mutex (:2861), so 1ff77 is most likely in the base. `CONFIG_DEBUG_MUTEXES` is off, where mutex_destroy is a no-op, so b2fdb6d0 alone is unlikely to explain the reset. Backport it anyway as hygiene.
  - **Blind spot:** `SOFTLOCKUP_DETECTOR` and `HARDLOCKUP_DETECTOR` are off (only `HAVE_HARDLOCKUP_DETECTOR_BUDDY`), so an IRQ storm or a stuck CPU would be completely silent. Candidate for the next batch: enable both (buddy hard-lockup detection) and confirm ramoops/pstore, so the last kernel words survive. Then reproduce once with the usbwatch script running.
  - **Mitigation idea:** a udev/role hook that downs usb0 when the role leaves device.
  - Runtime watcher script (role, UDC state, usb0, `dmesg -w`, synced every 0.5 s, plus ucsi/dwc3 dyndbg) is ready in chat history if more visibility is needed.
  - Practical impact is low: it needs an active SSH or traffic session over USB, then docking.
  - **Visibility needed:** gadget connects produce no kernel lines; check whether ramoops is set up (`dmesg | grep -i ramoops`), so the last kernel lines survive a reset.
- **Rare first-boot USB-C stall after a reboot with the dock attached** (ADSP restart while attached → partner type 0, or endless USB 2 `connect-debounce`): only seen on reboots out of charging mode, avoided by the in-place start; menu restarts tested clean. 0029 (CONNECTOR_RESET) was accepted by the PPM and ignored; kept in patches/ for reference only.
- **Built-in Wi-Fi:** working since 20 Dec with profile B (see Current state); the old stock-firmware assert (note m) is superseded. Open: put the unit and drop-ins into the repo (`deb-wifi-b`); intermittent partial dock enumeration (USB 3 hub without the NIC or the USB 2 companion; replug fixes it), cause unproven.
- **USB-C → DP adapter (Microsoft 1859)**: link trains, black picture, AUX dies after ~30 s, occasional reset on plug; Plasma dies with it. Suspects: adapter power/VCONN (PMIC Type-C registers are not readable from Linux), 4-lane mode.
- **4-lane DP over USB-C**: msm DP takes max lanes from DT only (`data-lanes = <0 1>`); needs DT `<0 1 2 3>` + lane cap from the altmode state. Gives 1440p@144 on a DP input. Through the dock's HDMI the monitors only offer 1440p@60.
- **Hardware video decode (iris):** prior art on SM8475. Thread: https://kernelthread.org/t/20261213202621.158194-1-dev%40farias.me (Zenfone 9: `qcom,sm8450-iris` compatible, milos-based platform data, fw `vpu20_4v.mbn`, decode H.264/HEVC/VP9 bit-exact). Encoder fix in Seeker0472/liuqin-nixos (patches 0043–0045). Browser path, **correcting an earlier claim** (19 Dec): a VA-API→stateful-V4L2 bridge exists. royka1/diting-ubuntu (SM8475) ships `libva-v4l2-stateful` installed as `msm_drv_video.so`, and Firefox and Chromium hardware-decode H.264/HEVC/VP9 on iris. Caveats: NV12 only, no 10-bit, no AV1, encoder off, needs their kernel r38+ (spurious EOS before that). Alternative: radxa-pkg/qcom-va-driver (other Qualcomm SoCs). Plan: (1) iris + DT + fw on oneli; (2) prove H.264 decode directly via V4L2 (`ffmpeg -c:v h264_v4l2m2m`); (3) VA-API bridge with real playback (vainfo, Vivaldi, Firefox); (4) latency check with a VA-API client such as Moonlight, since browser playback can't show it. Browser rendering is already GPU (ANGLE on freedreno); Vivaldi now: `vaInitialize failed`, decode in software.
- Audio over DP, internal panel/touch, cameras, modem, sensors, suspend (deep suspend never resumes).

## Ruled out on 19 Dec (do not re-test)
UFS write load (3×1 GiB direct survives); PTN3222 repeater config (host-mode registers even in bad boots); USB port cycling (breaks the dock; off); module set as reset cause; snapshot/I²C reads; CONFIG_BOOT_CONFIG (incompatible with the FDT adapter → 0024).

## Recovery
- Fastboot: Volume Down at power-on. Flash an older image from `~/oneli/shell`.
- Boot loops burn `slot-retry-count:a`; at 0 slot a is marked unbootable and the bootloader falls to the empty slot b (instant loop, no text): `fastboot flash boot_a <img> && fastboot --set-active=a && fastboot reboot`.
- Rescue without Debian: `cd ~/oneli/shell && python3 ~/oneli/razr2022_nuc/tools/native-shell/pack-v4.py Image ramdisk.lz4 rescue.img oneli.shell && sudo fastboot boot rescue.img` (lab ramdisk SSH at 172.16.42.1, Debian mounted at /debian).
- Hung display stack: `echo 1 > /proc/sys/kernel/sysrq; echo b > /proc/sysrq-trigger`. No picture but KWin dead: `systemctl restart sddm`.
- Stock Android: stock boot.img to boot_a + `fastboot -w`; partition tables `fastboot flash partition gpt.bin` from the stock package (Lynx Windows `C:\ProgramData\RSA\Download`).

## Lab setup (Lynx, WSL)
- Phone on USB: Windows `usbipd attach --wsl --busid 1-1 --auto-attach`; WSL `sudo ip link set enx020e11000002 up; sudo ip addr replace 172.16.42.2/24 dev enx020e11000002`.
- Build: `cd ~/oneli/razr2022_nuc && git pull -q && bash tools/native-shell/build-combined.sh 2>&1 | grep -E "init:|build id|config \(|CHECK|TOO LARGE|DONE"`; flash `sudo fastboot flash boot_a ~/oneli/shell/oneli-shell-<hash>.img && sudo fastboot --set-active=a && sudo fastboot reboot`; then `bash tools/native-shell/push-modules` (or `push-modules root@172.16.42.1`). Options: `RELEASE=1`, `TRIM=0`, `EXTRA_PATCHES=`, `EXTRA_CONFIG=`.

Prior art: `claude/sm8475-prior-art.md`; repo `docs/sm8475-prior-art.md`.
