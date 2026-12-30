# Mobile data on the eSIM: plan, 30 December 2026

**Goal:** data and SMS on an eSIM added from Linux. No voice calls: the sister phones have no sound in them or only 3G calls. **This phone must not be anybody's only phone for emergency calls.**

**Done:** the modem runs with its own files, Linux reads the eSIM ([record](cellular-esim-2026-12-29.md)). **Nothing here is released, no activation code yet.**

## It can work on this chip

| Phone, all SM8475 | What works there |
|---|---|
| Motorola ThinkPhone [`bronco`](https://github.com/sm8475/bronco/blob/main/ml_docs/parts/modem.md), nearest to ours | data over 4G and 5G, IPv4 and IPv6, receiving SMS. Data with ModemManager in postmarketOS too. It needs the same files from `persist`, with the same message without them |
| Xiaomi [`diting`](https://github.com/royka1/diting-ubuntu) | data over 4G and 5G, SMS both ways, ModemManager |

## The kernel

The data path is IPA v5.1. Mainline does not have it, looked at on 30 December (`f69035c`, after 7.4).

- **Take version 3 by Esteban Urrutia, three patches** ([esteuwu/linux-patches](https://github.com/esteuwu/linux-patches/tree/main/b4/sm8450-ipa)), instead of the 13 older ones in `cellular/ipa`. Same data but for one optional memory region, tested by him on `bronco`. The older ones go.
- Ours on top: `memory-region = <&ipa_gsi_mem>` and `ipa_fws.mdt`. His patch loads into `ipa_fw_mem`, but Motorola's `cape.dtsi` names `ipa_gsi_mem`, as `diting` does.
- **Base is the installed `margay4-paired`.** Our patch `0001` no longer applies there, the flip battery changed the same lines. It becomes a file of its own, `sm8475-motorola-oneli-cellular.dtsi`.

**Tried offline:** the 119 patches of `margay4-paired`, `0003`, `0004`, the three of IPA and that file apply. IPA, `rmnet`, `qrtr` and the device tree compile without a warning (clang, not cat5's gcc). `tree-check`: the kernel joins this tree. No whole kernel was built. No new setting is needed.

`check-recipe` has to expect one more change: his patch moves the node `sram@146aa000` to `sram@14680000`. The addresses inside it stay the same.

## Steps

Every start from RAM, `boot_a` untouched, partitions compared, modem on copies, as before.

| | What | Plan needed | Passed when | If not |
|---|---|---|---|---|
| **0** | Offline: recipe, scripts for `margay4-paired`, `lpac` with HTTP, stand-in tests. One PR | no | your review | |
| **1** | Build, then **start A:** NFC chip on, IPA loaded, then the modem. Radio off, then on | no | `rmnet_ipa0` is there, 10 minutes without a crash, eSIM read, networks seen | without IPA nothing below makes sense: stop, look at the log |
| **2** | The owner gets a plan. **Start B:** profile on the chip, then connect | **yes, only now** | registered, a page and 10 MB over mobile data with Wi-Fi off, SMS both ways, temperature noted | the profile stays on the chip, a repeat needs no new code |
| **3** | Permanent: services, kernel installed | | its own plan and release | |

**A and B can be one start** (the owner asked, 30 December). When A has passed, the phone stays on, the owner gets the plan, and B goes on in the same start. A second start is needed only if A fails, if the phone restarts, or if the plan comes later. So the script has two commands, and the second one works in the same start or in a fresh one.

**Start A also answers, without extra starts:** is the radio needed for the eSIM, and is switching the cards needed when the chip has power first? It lists which profiles are on the chip. **Nothing is deleted.**

**Start B, in this order:** list profiles · download (`lpac profile download`, over Wi-Fi) · enable · send the notifications · activate the SIM session · **4G only at first** · ModemManager with the plan's APN · test · only then 5G. `bronco` loses 4G when a roaming SIM is refused on 5G.

## For the owner, only before start B

- **A plan with a number, if SMS is wanted.** Many travel eSIMs carry data only.
- The smallest monthly or prepaid plan is enough. Codes often work once, so buy it when start A has passed.
- **The code is typed on the phone, into a prompt that does not show it.** Not into the chat, GitHub or a command line.

## New risks

- **First lasting change:** the profile is written to the eSIM chip. The phone's partitions are still never written.
- IPA talks to the modem through shared memory. A wrong value crashes the modem or resets the phone. margay4-paired comes back after a restart.
- An older cover letter reports the modem hanging at reboot. The script stops the modem before every restart.
- The radio is on for longer in start B. The script reads the temperatures and ends the test at the limit that you set.
- Settings are forgotten at each start (`rmtfs -r`). For step 3 it writes into the copies, never into the partitions.

## Questions to `coordinator`

1. The flip battery's service belongs to the kernel name `margay4-paired`. In a RAM start of another name: leave the flip pack switched off, or let `flip` allow the name?
2. Which temperature ends start B?
