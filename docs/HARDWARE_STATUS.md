# Hardware register · 22 December 2026

Use [STATUS](STATUS.md) for the chronology and [NEXT_TASKS](NEXT_TASKS.md) for authority. “Observed” means reported on the development handset under the stated conditions. “Offline” means source or host work only. “Open” includes hardware whose actual presence or variant is unknown. Package IDs refer to [unassigned work](ASSIGNMENTS.md). Astra retains the backlog until relay.

Sources: [18 December inventory](notes/hardware-todo-2026-12-18.md), [native lab record](native-status.md), [ports comparison](notes/sm8475-ports-review-2026-12-22.md), [cold controls and rail map](handoffs/oneli-cold-start-prep-2026-12-22.md), [Profile B](WIFI_REVIEW_2026-12-20.md). Older candidate labels and port analogies are not part identification.

| Area | Evidence and limitation | Owner or next discriminating check |
|---|---|---|
| Boot, UFS, Debian | Observed desktop on A, userdata root. UFS clock warnings occurred on good and bad boots. | Astra / R. Match image and modules. Retain the stock layout. |
| Cold reset, watchdog, logging | Warm and cold outcomes differ. The audio bisect recorded reboot / 0x4000. The 16 Dec panic setting is historical. Neither the reset initiator nor current panic timeout follows from those fields. Journal receipt times can hide replay. No complete last-second record. | Owner / Astra. Section 1 collection first. Check final config and actual registration. |
| CPU, cpufreq, TSENS, PMIC ADC | Reported 95.1 °C junction and DCVSH interrupts. Battery around 31 °C reported separately. No verified skin limit. IRQ counts alone do not quantify throttling. | T. Map telemetry and constraints before sustained load, including long Iris and GPU runs. |
| Battery, charger, PD, power output | Battery reports and charging-mode key path observed. Limits, physical pack coverage, reverse power and wireless charging unknown. | P. Verify reported channels and hardware presence. |
| Flip battery | BQ27426 and SGM41516D identified in inventory. Native ownership and balancing unknown. | P. Trace both packs and firmware ownership. |
| Suspend and idle | Deep sleep failure reported. Failing resume stage unknown. | S. Separate runtime PM, s2idle and deep paths. |
| USB-C, UCSI, gadget, dock | ACM, NCM, USB 3, Ethernet and storage observed. Queued NCM → dock reset 3/3, no queued session 0/4. Partial hub enumeration is separate. | U. Compare role teardown and hub traces separately. |
| External display | 2560×1440 dock observed. Microsoft 1859 worked on battery on 20 Dec. Boot attached and USB-C replug failed to restore output. Reconnecting the DP cable at the adapter restored it, also needed after an SDDM restart. Earlier black output and AUX loss remain historical. Four-lane mode open. | U. Preserve two-lane USB coexistence and unplug recovery. |
| GPU, GMU, Vulkan | Freedreno rendered. Turnip enumerated. The 20 Dec HFI bandwidth-vote timeout followed adapter replug after glmark2 (518). Mesa 26 was newly installed. Restarting SDDM and reconnecting DP recovered the session. The 900 MHz OPP is a table maximum. | G. Resolve A730v3 versus Turnip 725 (0x7030002). Separate Mesa, hotplug and GPU effects. |
| Iris, Venus, VA-API | [Decoder](handoffs/oneli-iris.md) and [playback kit](handoffs/oneli-video-userspace.md) offline. No hardware frames yet. | Owner after cold isolation. Direct H.264 then reopen, VA-API, browser, Moonlight. Encoding deferred. |
| Wi-Fi and external NICs | Internal Profile B 5 GHz and dock Ethernet observed. Installer equivalence, 2.4 GHz and USB Wi-Fi unconfirmed. | R. Preserve firmware links and drop-ins. Verify upgrade and rollback. |
| VPN, DNS and discovery | [WireGuard workaround](handoffs/oneli-wireguard-policy-routing-2026-12-21.md) recorded. Full tunnel, DNS, IPv6 and mDNS remain open. | R. Check actual routing config and captive-portal recovery. |
| Bluetooth | Keyboard coexisted with Profile B. 19 Dec reported 3/3 clean with BT blocked and clean delayed starts. Audio was enabled and true cold conditions are uncertain. Pairing persistence and audio profiles remain open. | Astra. Do not attribute cold resets to replayed setup messages. |
| Internal panels, touch, hinge | Boot text observed. Inner and cover panel variants, input and fold routing unresolved. | D. Identify each independently. |
| Camera, flash and CAMSS | Active investigation. No acceptance inferred. | Existing camera agent. Coordinate CAMCC, rails, IOMMU and bandwidth before integration. |
| Fingerprint | Separate [branch evidence](https://github.com/Drzet/razr2022_nuc/tree/9a3461843da956977bd361db2af9f8e2507e3f9a). No runtime acceptance. | Existing fingerprint agent. Keep changes separate from default build. |
| Audio, ADSP and DSPs | 22 Dec 00:00 with FastRPC blocked, audio excluded was clean and audio enabled looped immediately. 0031–0034 still looped at 00:30. Default trim since e929714 excludes internal audio. USB audio via the dock works. DP audio, speakers, microphones, codec and headset paths open. [PDR](handoffs/oneli-adsp-audio-race.md) optional only. | A owns ADSP remoteproc and PDR review. Resolve the audio reset before enablement. P consumes telemetry only. |
| Buttons and haptics | Power key observed. Volume mapping and haptics incomplete. | D. Check input topology and preserve recovery keys. |
| SLPI sensors and SAR | Motion, compass, light, proximity and capacitive sensors unverified. | Backlog. Map services and interrupt ownership. |
| Cellular, SIM, GNSS and NFC | No accepted native operation. | Backlog. Establish hardware and dependencies from existing evidence. |
| Installation and recovery | Lab and release profiles differ. No alpha qualification. | R. Prove clean-host reproducibility, rollback and recovery before release. |
