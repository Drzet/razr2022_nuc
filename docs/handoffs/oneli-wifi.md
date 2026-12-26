# Wi-Fi: losses, delay, and the ipcrouter message · 26 December 2026

Branch `claude/wifi`, on `astra/margay2` `a0d86f8`. Sources only, **no build, nothing ran on the phone.** Evidence: `wifi-slow-2026-12-26.md`.

| Question | Answer |
|---|---|
| Losses | **Power saving**, as measured. Repair is a setting, no kernel |
| Delay over 100 ms | **Not settled by the sources.** Four candidates below, one test separates them |
| ipcrouter message | **Not patch 0010** [SOURCE]. Most likely our own sensor program being ended |

## Losses: switch power saving off for good

- Same chip elsewhere: high delay and loss with it on ([Lenovo forum](https://forums.lenovo.com/t5/Other-Linux-Discussions/QCNFA765-Linux-ath11k-wifi-crippled-high-latency-packet-loss-frequent-disassociations-T14s-AMD/m-p/5252399), [Red Hat 2262577](https://bugzilla.redhat.com/show_bug.cgi?id=2262577)). The Zeus port (SM8450, same chip) ships with it off (`436bb0b1`).
- It does more than sleep: mac80211 then also asks the router for "dynamic SMPS", which lets the phone listen on **one** antenna (`__ieee80211_request_smps_mgd()`). Our two differ by 10 dB. That this is where the answers get lost is [INFERRED].
- **Proposal:** `/etc/NetworkManager/conf.d/oneli-wifi.conf` with `[connection]` and `wifi.powersave = 2`. NetworkManager sets it before it joins, so the router never hears of power saving. Costs some battery. **Not on the phone, for Astra to decide.**

## Delay: the candidates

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

## The one test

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

`test-wifi` passes, four times in a row: every cause simulated and found alone, two causes together, interruptions, seven wrong versions noticed. It caught one wrong conclusion in the first version: a round that happened to have no scan got the credit.

## `invalid ipcrouter packet`

- **The text is misleading.** `qrtr_endpoint_post()` returns the same error for a sound packet **whose receiver is gone** or whose queue is full. A damaged one with a wrong version would add `qrtr: Invalid version`.
- **Who goes away:** `oneli-orientation` runs `ssccli` only while the desktop uses the sensor, and ends it otherwise. Its port is gone at once, the DSP hears of it at the same moment. What is still on the way has no receiver. That fits two messages in one moment, for example when the login window hands over to the desktop [INFERRED].
- **Why not 0010:** it holds back only what arrives before the driver is ready. At 195 s it is ready, and then the same data goes to the same function at once, as before. Nothing is changed, doubled or delayed.
- **Harmless**, nothing to repair. Why the older logs have none is open. The test counts them per start and kernel and names what else happened in those seconds.
