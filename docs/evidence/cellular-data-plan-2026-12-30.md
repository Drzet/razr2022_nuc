# Mobile data on the eSIM: plan, 30 December 2026

**Goal:** data and SMS on an eSIM added from Linux. No voice calls: the sister phones have no sound in them or only 3G calls. **This phone must not be anybody's only phone for emergency calls.**

**Done:** the modem runs with its own files, Linux reads the eSIM ([record](cellular-esim-2026-12-29.md)). **Mobile data works since 30 December, see the result.** What follows it is the plan as it was.

## Result

30 December, recipe `8e467bf895db`, started from RAM. From `coordinator`'s entry in the queue, the full output is private on cat5.

| Part | Result |
|---|---|
| A, without a plan | passed. The eSIM answers **with the radio off** when the NFC chip has power before the modem starts |
| B, with a plan, 22:53 | `PLAN-YES`: profile loaded, network found, roaming. **10 MB over 4G at 39 Mbit/s, over 5G at 59 Mbit/s.** IPv4 only |
| Both | no crash, partitions unchanged, batteries at most 34 °C |
| Not tried | text messages, the plan has data only |

**Three failures before that, one cause.** `lpac` sends the profile in pieces of 120 bytes, and this chip refused the first step each time (`initialiseSecureChannel`, `invalidSignature`). `lpac` only said `unknown,unknown`. With `LPAC_CUSTOM_ES10X_MSS=255` it worked. `phone` sets that now, the wrapper on the phone does no harm. The stand-in test fails without it.

**Next:** [the permanent kernel](cellular-permanent-plan-2026-12-30.md).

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
| **1** | Build, then **start A:** NFC chip on, IPA loaded, then the modem. Radio off, then on | no | `rmnet_ipa0` is there, 5 minutes without a crash, eSIM read | without IPA nothing below makes sense: stop, look at the log |
| **2** | The owner gets a plan. **Start B:** profile on the chip, then connect | **yes, only now** | registered, a page and 10 MB over mobile data with Wi-Fi off, SMS both ways, temperature noted | the profile stays on the chip, a repeat needs no new code |
| **3** | Permanent: services, kernel installed | | its own plan and release | |

**A and B can be one start** (the owner asked, 30 December). When A has passed, the phone stays on, the owner gets the plan, and B goes on in the same start. A second start is needed only if A fails, if the phone restarts, or if the plan comes later. So the script has two commands, and the second one works in the same start or in a fresh one.

**Start A also answers, without extra starts:** is the radio needed for the eSIM, and is switching the cards needed when the chip has power first? It lists which profiles are on the chip. **Nothing is deleted.**

**Start B, in this order:** list profiles · download (`lpac profile download`, over Wi-Fi) · enable · send the notifications · activate the SIM session · **4G only at first** · ModemManager with the plan's APN · test · only then 5G. `bronco` loses 4G when a roaming SIM is refused on 5G.

## For the owner, only before start B

- **A plan with a number, if SMS is wanted.** Many travel eSIMs carry data only.
- The smallest monthly or prepaid plan is enough. Codes often work once, so buy it when start A has passed.
- **The code is typed or pasted at cat5, into a prompt of `run-cellular plan` that does not show it.** Not into the chat, GitHub or a command line.

## New risks

- **First lasting change:** the profile is written to the eSIM chip. The phone's partitions are still never written.
- IPA talks to the modem through shared memory. A wrong value crashes the modem or resets the phone. margay4-paired comes back after a restart.
- An older cover letter reports the modem hanging at reboot. The script stops the modem before every restart.
- The radio is on for longer in start B. The script reads the temperatures and ends the test at the limit that you set.
- Settings are forgotten at each start (`rmtfs -r`). For step 3 it writes into the copies, never into the partitions.

## Answers of `coordinator`, 30 December

- **Flip battery stays off** in this kernel. `oneli_flip` must not load, the monitor has to run, nothing may charge the pack.
- **Stop at 43 °C in either battery**, radio first, then the modem. No limit for the chip.
- 5 minutes for part A. Part B only after part A has passed with the same recipe.

## Step 0: what was written

**Recipe `8e467bf895db`** in [`cellular/`](../../tools/native-shell/optional/cellular), name `margay4-paired-cellular`: the 119 patches of `margay4-paired`, three for IPA, `0001` (modem and IPA in a file of their own), `0003`, `0004`.

What a start from RAM changes against `margay4-paired`, and `check-recipe` allows nothing else:

| Device tree | |
|---|---|
| `remoteproc@4080000` | on, firmware `modem.mdt` |
| `memory@c0000000` | new, memory shared with the modem |
| `ipa@3f40000` | new, firmware `ipa_fws.mdt` into `8b910000` |
| `sram@146aa000` | becomes `sram@14680000`, with the modem's tables. The two parts inside keep their addresses |

| Command on cat5 | |
|---|---|
| `run-cellular build`, `tools` | as before. `tools` also brings ModemManager, masked, and `lpac` with HTTP |
| `run-cellular go` | part A. When it has passed, the phone waits up to two hours, radio off |
| `run-cellular plan` | part B, in the same start or in a new one. What fails can be tried again without a restart |
| `run-cellular back` | ends a waiting session, back to `margay4-paired` |

- **The activation code** goes from the prompt over the cable into a file in the phone's memory, root only, and is deleted after use. `lpac` got a small change so that it reads the file: the process list shows `@code`. Tried with the real program and a made-up code. The number for the test message is visible there for some seconds, for the owner only.
- **`lpac` does not check the server's certificate**, its default. The eSIM itself checks the server's signature before it takes a profile.
- **Mobile data is proven by the interface's own counter**, Wi-Fi may stay on.

**Tested offline:** 125 patches on a clean tree, every changed file compiled without a warning (clang, not cat5's gcc), the kernel joins the tree, `check-recipe` against the two real trees and four wrong ones, 155 cases with stand-ins. **Not tested:** a whole kernel, IPA on this phone, ModemManager with this modem, loading a real profile.
