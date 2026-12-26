# Wi-Fi: losses, delay, and the ipcrouter message · 26 December 2026

Branch `claude/wifi`, on `astra/margay2` `a0d86f8`. **No build.** Evidence: `wifi-slow-2026-12-26.md`. The first run on the phone is below.

| Question | Answer |
|---|---|
| Losses | **Power saving**, as measured. Repair is a setting, no kernel |
| Delay | **Shown on the phone, 18:41: the answers wait for the router's beacon, as for a sleeping phone, although power saving is off.** Why it stays asleep: second run |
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
- **Losses and delay are very likely one fault** [INFERRED]: about 3 of 5 answers get through per beacon, the rest is dropped. That is what makes pages slow and video stop.
- **Why "off" is not enough** [SOURCE for the order, INFERRED as the cause]: NetworkManager leaves the setting alone by default, the kernel starts with it on. So the phone joins with it on, and `iw ... off` comes later. Then ath11k only tells the chip. Whether chip or router really follow is not visible.
- **Second suspect:** the sleeping times of Wi-Fi 6 (TWT). ath11k switches them on whenever the router offers them, independent of power saving (`mac.c`, `BSS_CHANGED_TWT`).

## Second run, for the owner

```
tools/native-shell/optional/wifi/wifi-test join
```

At most three minutes, no build, no restart. **The phone leaves its Wi-Fi and joins again.** In this order, and it stops at the first that helps:

| Helps | Then |
|---|---|
| on and off again | the setting below, chip or router miss the first "off" |
| joined anew, off from the start | **the setting below is the whole repair** |
| only without Wi-Fi 6 | small kernel patch: no TWT for this chip, to be tried first |
| nothing | newer firmware `04866.5`, files only |

If one of the first two helps, power saving stays off until the next restart. Otherwise all is put back.

**Not excluded: the router itself. cat5 shows the same pattern (26 December, 19:37).** Ping from cat5 (Raspberry Pi 5, another maker's Wi-Fi chip) to the router, same area, once a second, 23 sent:

- 3 lost, times 4 to 98 ms, two outliers of 162 and 480 ms. Median 42 ms, 8 of 19 shown over 50 ms.
- The times climb by about 22 ms from one ping to the next and fall back near 100. That is what a beacon interval of 102.4 ms gives at one ping a second: **cat5's answers wait for the beacon too.** The same times in shuffled order fit as well in 0 of 400 tries.
- **Open:** whether cat5 had power saving on. If so, waiting is expected there and says nothing about the router. Next: cat5 with it on and off, twice each. `wifi-test join` waits for that.

| cat5 with power saving off | Then |
|---|---|
| answers in a few ms | router serves an awake device properly, the fault is on the phone: `wifi-test join` |
| still waits for the beacon | two different chips, one router: look at the router first, nothing to change on the phone |

## Searched for, 26 December: existing solutions

| Found | Means for us |
|---|---|
| Lenovo forum, same chip: `off` alone failed after suspend, **on and then off again** brought normal times back | Same picture, there after suspend. It is step 1 of the second run |
| Setting `wifi.powersave = 2` is the common published remedy | Same as the proposal below |
| Red Hat 2262577, same chip: stable and fast only with power saving off | supports the setting |
| ath12k, the sister driver: power saving [taken out in October 2025](https://lkml.org/lkml/2025/10/28/246) for poor performance, [back in 2026](https://github.com/qualcomm-linux/ubuntu-qcom-kernel/pull/167) with a DTIM correction | Other driver, a hint only |
| iwlwifi [no longer offers TWT](https://lkml.iu.edu/hypermail/linux/kernel/2203.1/02604.html), because some routers mishandle it | Precedent for the small patch, there because of crashes, not delay |
| ath11k upstream since August 2026, by commit titles | No fix for this |

Nobody found describes our exact case: `off` fails **without** a suspend before it. That part stays open until the second run.

## The setting: power saving off for good

- Same chip elsewhere: high delay and loss with it on ([Lenovo forum](https://forums.lenovo.com/t5/Other-Linux-Discussions/QCNFA765-Linux-ath11k-wifi-crippled-high-latency-packet-loss-frequent-disassociations-T14s-AMD/m-p/5252399), [Red Hat 2262577](https://bugzilla.redhat.com/show_bug.cgi?id=2262577)). The Zeus port (SM8450, same chip) ships with it off (`436bb0b1`).
- It does more than sleep: mac80211 then also asks the router for "dynamic SMPS", which lets the phone listen on **one** antenna (`__ieee80211_request_smps_mgd()`). Our two differ by 10 dB. That this is where the answers get lost is [INFERRED].
- **Proposal:** `/etc/NetworkManager/conf.d/oneli-wifi.conf` with `[connection]` and `wifi.powersave = 2`. NetworkManager sets it before it joins, so the router never hears of power saving. Costs some battery. **Not on the phone, for Astra to decide.**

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

`test-wifi` passes, three times in a row, for both runs: every cause and every cure simulated, interruptions, ten wrong versions noticed. It caught one wrong conclusion in the first version: a round that happened to have no scan got the credit.

## `invalid ipcrouter packet`

- **The text is misleading.** `qrtr_endpoint_post()` returns the same error for a sound packet **whose receiver is gone** or whose queue is full. A damaged one with a wrong version would add `qrtr: Invalid version`.
- **Who goes away: open.** I had suspected our own rotation program at the change from login window to desktop. The run does not confirm it: at 195 s and 1200 s nothing of that kind was in the log. Six messages in one start of `margay2`, none in four other starts of it, none in three of `margay1`. Too few to blame or clear a kernel by counting.
- **Why not 0010:** it holds back only what arrives before the driver is ready. At 195 s it is ready, and then the same data goes to the same function at once, as before. Nothing is changed, doubled or delayed.
- No damage seen: no broken packet in any start. **Left until Wi-Fi is done.**
