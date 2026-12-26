# Wi-Fi: losses, delay, and the ipcrouter message · 26 December 2026

Branch `claude/wifi`, on `astra/margay2` `a0d86f8`. **No build.** Evidence: `wifi-slow-2026-12-26.md`. The first run on the phone is below.

| Question | Answer |
|---|---|
| Losses | Worse with power saving on (evidence). **The 40 % at 50 pings a second is a limit of the router, no fault: cat5 loses 42 % the same way** |
| Delay | **Shown on the phone, 18:41: the answers wait for the router's beacon, as for a sleeping phone, although power saving is off.** Much better after a new joining with it off, best without Wi-Fi 6, see the third run |
| ipcrouter message | By the source not patch 0010. My explanation of it is not confirmed, see the end |

## First run, 26 December 18:41, margay2

Signal -62 dBm, DTIM 1, 160 MHz, power saving off for the test.

| Round | Lost | Median | Over 50 ms | Scanning | Late answers at the beacon |
|---|---|---|---|---|---|
| as it is | 0 % | 88 ms | 70 % | 0 % | **100 %** |
| CPU awake | 0 % | 78 | 66 % | 0 % | 100 % |
| PCIe awake | 0 % | 82 | 69 % | 0 % | 100 % |
| as it is, again | 0 % | 78 | 67 % | 0 % | 100 % |
| 50 a second | **40 %** | 88 | 73 % | 0 % | 100 % |

- **Out:** scans, CPU, PCIe link (L1). Sending is good: 1297 MBit/s at the end, nothing unacknowledged. That also speaks against a missing amplifier supply.
- **Losses and delay are very likely one fault** [REFUTED by the third run]: about 3 of 5 answers get through per beacon, the rest is dropped. That is what makes pages slow and video stop.
- **Why "off" is not enough** [INFERRED, open again after the third run]: NetworkManager leaves the setting alone by default, the kernel starts with it on. So the phone joins with it on, and `iw ... off` comes later. Then ath11k only tells the chip. Whether chip or router really follow is not visible.
- **Second suspect:** the sleeping times of Wi-Fi 6 (TWT). ath11k switches them on whenever the router offers them, independent of power saving (`mac.c`, `BSS_CHANGED_TWT`).

## Second run (`wifi-test join`), 26 December 19:40, margay2

The router offers TWT. Power saving was on before.

| | Lost | Median | Over 50 ms | Late answers at the beacon | Lost at 50 a second |
|---|---|---|---|---|---|
| off, as in the first run | 0 % | 86 ms | 72 % | 100 % | 39 % |
| on and off again | 0 % | 87 | 71 % | 100 % | 40 % |
| joined anew (by hand), off from the start | 0 % | 36 | 43 % | 62 % | **41 %** |
| joined anew, without Wi-Fi 6 | not tried | | | | |

- I took the 41 % in the third line as refuting my explanation (asleep because it joined with power saving on). The third run puts that column in doubt, so the explanation is **open again**, for the delay.
- The shorter delay in the third line is one round. The third run shows the same after joining anew.
- **The printed result "Next is the newer firmware" was wrong:** the last step was left out. Debian's wpa_supplicant is built without `disable_he` (seen in Ubuntu's build of the package, made from Debian's). It has `disable_vht`, and the kernel leaves out Wi-Fi 6 with that too (`mlme.c`, `ASSOC_REQ_DISABLE_VHT`). Corrected in the test.

## Third run (`wifi-test wifi6`), 26 December 19:57, margay2

Router offers TWT, power saving off for the test, both new joinings with it off.

| | Lost | Median | Over 50 ms | Late answers at the beacon | Lost at 50 a second |
|---|---|---|---|---|---|
| with Wi-Fi 6 | 0 % | 78 ms | 60 % | 100 % | 39 % |
| without, 40 MHz | 1 % | **3** | **7 %** | - | 44 % |
| with Wi-Fi 6 again | 0 % | **4** | 35 % | 81 % | 42 % |

Median for every 3 s in the last round: 94, 4, 4, 4, 3 ms.

- **The printed result ("the same without Wi-Fi 6 ... next is the newer firmware") does not hold. Do not change the firmware for it.** The test wants delay and loss both gone, and only the loss stayed.
- **Loss at 50 a second and delay are two things, not one as I assumed.** The loss is there when the answers take 3 ms.
- **That loss is no fault of the phone** [MEASURED, 20:02: cat5, same router, 250 pings at 50 a second, 42 % lost]: in all seven rounds of the three runs 28 to 31 answers a second come back, whatever was changed. The router answers only about 30 pings a second. Every conclusion from that column in all three runs is void. The test no longer sends more than 20 a second.
- **The delay got better after each new joining with power saving off**, also with Wi-Fi 6 (60 to 73 % late before, 43, 7 and 35 % after). It is best without Wi-Fi 6, but that is one round. Whether the joining, Wi-Fi 6 or the channel width does it is open.
- The losses in the evidence (47 % at 5 pings a second with power saving on) are a different matter and stand.

## Next: first the router, then the setting

1. **The router's own firmware has known Wi-Fi trouble**, and the owner sees it on other devices too since its last update. All figures here were taken with it. He updates the router first. Nothing to do on the phone. Whether that has anything to do with the delay is open: the reports speak of weak signal, not of answers held for the beacon.
2. Then, for the owner:

```
tools/native-shell/optional/wifi/wifi-test setting
```

Two minutes, no build, no restart, one new joining, perhaps by hand. It measures as it is, puts in the setting below, joins anew and measures four times 15 s. **It stays only if it helps**, otherwise it is taken away again.

| It says | Then |
|---|---|
| not slow to begin with | the router was it, nothing to do on the phone |
| repairs it | done. The setting goes into the image |
| much better, not gone | setting stays, then the patch without TWT |
| does not repair it | patch without TWT, after that newer firmware |

**The router answers another device promptly (26 December, 19:39).** Same router, same area, one ping a second, by hand:

| | Sent | Lost | Median | Over 50 ms |
|---|---|---|---|---|
| Phone, 19:37 | 23 | 3 | 42 ms | 8 of 19 shown |
| cat5 (Raspberry Pi 5), 19:39 | 25 | 1 | **3.7 ms** | 3 of 24 |

- So the delay belongs to **the phone, or to how phone and router get on**, not to the router in general. cat5 is on the Wi-Fi by the lab notes, not checked in this run.
- The phone's times climb by about 22 ms from ping to ping and fall back near 100. That is what a beacon interval of 102.4 ms gives at one ping a second: a second, independent sign that its answers wait for the beacon. Whether power saving was on for these pings was not noted.
- cat5's three slow answers (54, 96, 133 ms) show no such pattern.
- **Correction:** commit `ed93b451` gave the phone's figures as cat5's and suspected the router. Wrong, the two were mixed up.



## Searched for, 26 December: existing solutions

| Found | Means for us |
|---|---|
| Lenovo forum, same chip: `off` alone failed after suspend, **on and then off again** brought normal times back | Same picture, there after suspend. Tried in the second run, does not help here |
| Setting `wifi.powersave = 2` is the common published remedy | Same as the proposal below |
| Red Hat 2262577, same chip: stable and fast only with power saving off | supports the setting |
| ath12k, the sister driver: power saving [taken out in October 2025](https://lkml.org/lkml/2025/10/28/246) for poor performance, [back in 2026](https://github.com/qualcomm-linux/ubuntu-qcom-kernel/pull/167) with a DTIM correction | Other driver, a hint only |
| iwlwifi [no longer offers TWT](https://lkml.iu.edu/hypermail/linux/kernel/2203.1/02604.html), because some routers mishandle it | Precedent for the small patch, there because of crashes, not delay |
| ath11k upstream since August 2026, by commit titles | No fix for this |

Nobody found describes our exact case: `off` fails **without** a suspend before it. 

## The setting: power saving off for good

- Same chip elsewhere: high delay and loss with it on ([Lenovo forum](https://forums.lenovo.com/t5/Other-Linux-Discussions/QCNFA765-Linux-ath11k-wifi-crippled-high-latency-packet-loss-frequent-disassociations-T14s-AMD/m-p/5252399), [Red Hat 2262577](https://bugzilla.redhat.com/show_bug.cgi?id=2262577)). The Zeus port (SM8450, same chip) ships with it off (`436bb0b1`).
- It does more than sleep: mac80211 then also asks the router for "dynamic SMPS", which lets the phone listen on **one** antenna (`__ieee80211_request_smps_mgd()`). Our two differ by 10 dB. That this is where the answers get lost is [INFERRED].
- **Proposal, useful in any case, and perhaps the repair of the delay:** `/etc/NetworkManager/conf.d/oneli-wifi.conf` with `[connection]` and `wifi.powersave = 2`. The evidence had 47 % lost with it on and 1 to 9 % off. Costs some battery. **Not on the phone, for Astra to decide.**

## Delay: the candidates before the first run

Kept for the record. 1 and 3 are out, 4 is shown, 2 is open.

| Candidate | For | Against |
|---|---|---|
| **1 Scans while connected** | NetworkManager lets the radio search every 30 s if the signal is below -70 dBm, or below **-65** once it has seen a second access point (1.52, `nm_supplicant_config_add_bgscan()`). Measured: -65 to -70. ath11k allows one search 20 s and leaves the channel for 50 to 150 ms each time | nobody has looked whether a search was running |
| **2 Wi-Fi 6 mode or firmware** | Same chip, same picture, only in Wi-Fi 6 mode: average 275 ms, 8 % lost ([Launchpad 2058752](https://bugs.launchpad.net/ubuntu/+source/linux/+bug/2058752)). We run `04685`, there is a newer build of our very variant, [`04866.5`](https://lists.infradead.org/pipermail/ath11k/2026-March/008312.html) | that bug came and went with the kernel. What the new build changes is not said |
| 3 Something falls asleep: PCIe link (L1) or CPU | Zeus switched L1 off as well | there it was link errors under load, we have none. Waking takes micro- to milliseconds |
| 4 The router holds answers for the beacon, as for a sleeping phone | average near one beacon interval (102 ms) | power saving was off |

**Ruled out or worth nothing:**

- **The amplifier's supply S3E (M5 in my comparison of the sister ports) is probably not missing. I was wrong there.** Motorola switches it on only if the board file reports *no* external amplifier (`cnss_qmi.c`, "for IPA configuration only"), and `oneli` is fixed to the "epa" file, the one with external amplifier. Not proven: what our board file really reports. **Please do not add S3E.**
- **`tx retries 0` means nothing.** ath11k never fills it in (`rates[0].idx = -1`), it is always 0. Whether the router hears us well is open. The sending rate tells, the test prints it.
- L0s is off since `margay1`. Threaded NAPI (0089) and the new ath11k queue patches help under load, not on an idle link.

## The first test

```
tools/native-shell/optional/wifi/wifi-test
```

For the owner, phone on cat5 USB, joined to its Wi-Fi, at a place where it is slow, lying still. **Two and a half minutes, nothing to do.** It pings the router in five rounds: as it is, CPU kept awake, PCIe link kept awake, as it is again, steady traffic. Beside that it notes every scan and whether answers come with the beacon. No restart, nothing installed. It puts everything back, also after an interruption. No names and no addresses in the output.

| It says | Then |
|---|---|
| scans | longer interval or a fixed access point in NetworkManager, no build |
| PCIe link or CPU | that sleep off, first as a setting, then in the next kernel |
| beacon | power saving stays on inside the chip although it is off for Linux: firmware first |
| none of these | newer firmware `04866.5`, files only, no build. After that Wi-Fi 6 mode off |
| delay not there | nothing follows |

`test-wifi` passes for all three runs: every cause and every cure simulated, interruptions, 19 wrong versions noticed. It caught one wrong conclusion in the first version: a round that happened to have no scan got the credit.

## `invalid ipcrouter packet`

- **The text is misleading.** `qrtr_endpoint_post()` returns the same error for a sound packet **whose receiver is gone** or whose queue is full. A damaged one with a wrong version would add `qrtr: Invalid version`.
- **Who goes away: open.** I had suspected our own rotation program at the change from login window to desktop. The run does not confirm it: at 195 s and 1200 s nothing of that kind was in the log. Six messages in one start of `margay2`, none in four other starts of it, none in three of `margay1`. Too few to blame or clear a kernel by counting.
- **Why not 0010:** it holds back only what arrives before the driver is ready. At 195 s it is ready, and then the same data goes to the same function at once, as before. Nothing is changed, doubled or delayed.
- No damage seen: no broken packet in any start. **Left until Wi-Fi is done.**
