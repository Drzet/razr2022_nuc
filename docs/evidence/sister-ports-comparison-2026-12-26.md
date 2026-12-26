# Sister ports against ours, complete list · 26 December 2026

Queue `b6bf9ce7`, item 9. Reading only: no new patch, no build, no phone. Cellular is marked "other round" and was not judged.

**Result: the CPU capacities were not the only silent gap. Five more, none gives an error message:**

1. **M1:** the CPU never asks for faster memory. Both sister ports have the same gap.
2. **M3:** nobody asks for the core voltage that Motorola requires for storage at 850 MHz.
3. **M5:** the Wi-Fi transmit amplifier's rail is not described. Corrects our note of 16 December.
4. **M4:** Wi-Fi and USB are treated as not cache-coherent, which costs CPU time.
5. **D0082:** the PMIC temperature alarm can use wrong trip temperatures.

M2 (GPU memory speed) belongs to them, but was known and is ready as g10 and g11.

**What decides M1 to M3 without a build:** one read of `interconnect/interconnect_summary` and `pm_genpd/pm_genpd_summary` in `/sys/kernel/debug`, idle and under load. They show whether memory and CX are still held at the start level. Do not read `/sys/kernel/debug/gpio`, it has reset the phone.

**Heat:** M1, M2 and M3 can add heat if the start votes are already released, and save power if they are not. There is still no limit by case temperature.

| | have | need | unclear | not for oneli | other round | total |
|---|---|---|---|---|---|---|
| diting | 45 | 15 | 12 | 43 | 18 | 133 |
| perpetua PR 29 | 14 | 5 | 0 | 16 | 1 | 36 |
| Motorola | 6 | 5 | 11 | 1 | 1 | 24 |

"Need" means missing here and useful by the source. **None of it is proven on oneli.**

## Table

D = diting patch, P = perpetua commit, M = Motorola's device tree. "Have" with a number: our patch.

| No. | What | Verdict | Reason |
|---|---|---|---|
| D0001 | Bindings | have | Documentation only, base has the PHY and SoC names |
| D0002 | SM8475 in cpufreq blocklist, UBWC, pd-mapper | **need** | UBWC and pd-mapper: have. The blocklist entry is missing. Harmless today, but it must come first if the CPUs get an OPP table (M1), else the wrong cpufreq driver starts |
| D0003 | SM8475 SoC tree | have | Same nodes in our `sm8475.dtsi` |
| D0004 | diting board | not for oneli | Xiaomi board file |
| D0005 | Regulator steps | not for oneli | Xiaomi board file |
| D0006 | Boot voltages as minimum | have | Ours checked on 22 December |
| D0007 | ST touch driver | not for oneli | Other touch chip |
| D0008 | Touch node | not for oneli | Xiaomi board file |
| D0009 | Panel driver | not for oneli | Other panel |
| D0010 | Display node | not for oneli | Xiaomi board file |
| D0011 | DSC values from the panel | have | Our inner panel sets its own values |
| D0012 | Panel DSC values | not for oneli | Other panel |
| D0013 | GPU steps to 900 MHz | have | Same 13 steps and levels |
| D0014 | GPU on | have | 0012 |
| D0015 | Panel link rate, 90/120 Hz | not for oneli | Other panel |
| D0016 | ADSP on | have | In the base |
| D0017 | PCIe PHY binding | have | In the base |
| D0018 | PCIe PHY SM8475 | have | In the base |
| D0019 | PCIe0 PHY name | have | 0005 |
| D0020 | Wi-Fi and Bluetooth nodes | have | Own nodes, same rails. Amplifier rail: see M5 |
| D0021 | PCIe0 own MSI | have | 0014 |
| D0022 | CS35L41 amplifiers | not for oneli | Our amplifiers are WSA on SoundWire |
| D0023 | MI2S clock for codecs | not for oneli | Our amplifiers are WSA on SoundWire |
| D0024 | Loudspeaker card | not for oneli | Our amplifiers are WSA on SoundWire |
| D0025 | Battery property numbers | not for oneli | Xiaomi firmware. Ours answers with the normal numbers |
| D0026 | pmic-glink node | have | In the base |
| D0027 | GMU start limit 100 ms | have | In the base |
| D0028 | RTC on | have | in2 |
| D0029 | Modem on | other round | Cellular |
| D0030 | IPA 5.1 | other round | Cellular |
| D0031 | IPA node | other round | Cellular |
| D0032 | IPA resources | other round | Cellular |
| D0033 | IPA memory | other round | Cellular |
| D0034 | IPA group | other round | Cellular |
| D0035 | IPA IMEM address | other round | Cellular |
| D0036 | IPA groups | other round | Cellular |
| D0037 | IPA bandwidth | other round | Cellular |
| D0038 | IPA source group | other round | Cellular |
| D0039 | IPA region | other round | Cellular |
| D0040 | IPA region, 5.1 | other round | Cellular |
| D0041 | IPA binding | other round | Cellular |
| D0042 | IPA interrupt 654 | other round | Cellular |
| D0043 | IPA on | other round | Cellular |
| D0044 | Microphones on WCD938x | not for oneli | Own path, all pairs recorded on 25 December |
| D0045 | ADSP audio heap | unclear | Only for ADSP modules loaded at run time (echo canceller). Motorola has the heap too. Not needed for plain playback |
| D0046 | Voice call graphs | other round | Calls |
| D0047 | TDM ports | not for oneli | No TDM amplifier |
| D0048 | Speakers over TDM | not for oneli | Xiaomi board file |
| D0049 | Voice links | other round | Calls |
| D0050 | Container in several sub-graphs | other round | Made for the call graph |
| D0051 | Two microphone channels | not for oneli | Only acts on diting |
| D0052 | Earpiece switch | not for oneli | Xiaomi board file |
| D0053 | Amplifier I2C 400 kHz | not for oneli | No I2C amplifier |
| D0054 | SLPI on | have | 0013 |
| D0055 | Camera clocks parked | have | camera/0001, identical |
| D0056 | Camera domains keep registers | have | camera/0002, identical |
| D0057 | CAMSS SM8450 | have | camera/0003 |
| D0058 | CAMSS on | have | camera/0008 |
| D0059 | S5K4H7 binding | not for oneli | Other camera parts |
| D0060 | S5K4H7 driver | not for oneli | Other camera parts |
| D0061 | Ultrawide node | not for oneli | Other camera parts |
| D0062 | WL2866D binding | not for oneli | Other camera parts |
| D0063 | WL2866D driver | not for oneli | Other camera parts |
| D0064 | WL2866D node | not for oneli | Other camera parts |
| D0065 | Less log noise from DSP handover | not for oneli | Our base switches that interrupt off after the first one, the message no longer exists |
| D0066 | Ultrawide fix | not for oneli | Other camera parts |
| D0067 | S5KHP1 binding | not for oneli | Other camera parts |
| D0068 | S5KHP1 driver | not for oneli | Other camera parts |
| D0069 | Main camera node | not for oneli | Other camera parts |
| D0070 | C-PHY | have | camera/0010 |
| D0071 | C-PHY values | have | camera/0011 |
| D0072 | C-PHY rate per trio | have | camera/0012 |
| D0073 | C-PHY SM8450 | have | camera/0013, plus our 4560 step |
| D0074 | Main camera link | not for oneli | Other camera parts |
| D0075 | AK7314 lens | not for oneli | Other camera parts |
| D0076 | Lens node | not for oneli | Other camera parts |
| D0077 | Decoder binding | have | iris/0003 |
| D0078 | Decoder platform data | have | iris/0003 |
| D0079 | Decoder node | have | iris/0003 |
| D0080 | Decoder firmware differences | have | iris/0003 |
| D0081 | No encoder | have | iris/0002 |
| D0082 | PMIC temperature alarm reads the wrong table | **need** | **Silent.** Same fault in our driver: thresholds above step 0 come from foreign memory, so trip temperatures are wrong. Two lines. Which of our PMICs is hit is not shown |
| D0083 | Decode-order output | have | iris/0005 |
| D0084 | Timestamp fault | have | iris/0001 |
| D0085 | DSP requests lost in suspend | unclear | Only with suspend, which is masked. Take it together with suspend |
| D0086 | Both channels for amplifier pair | not for oneli | CS35L41 only |
| D0087 | nfa765 firmware by machine | not for oneli | We choose the folder by service (profile B) |
| D0088 | Wi-Fi calibration name | not for oneli | Xiaomi board file |
| D0089 | Threaded NAPI | unclear | Waits for the download test on `margay1`, as queued. **Test M4 first or together:** it can cause the same load on cpu0 |
| D0090 | GPU recovery can wait for ever | **need** | = g05, applies on `margay1`. Left out on 25 December. Lock-up without message |
| D0091 | Charging current positive | not for oneli | Ours is already positive: +553 mA on the charger, 22 December. The patch would turn it round |
| D0092 | GPU stays on for 1 s | not for oneli | Rejected: hides the race, costs power. g01 and g02 fix it |
| D0093 | Xiaomi status message | not for oneli | Xiaomi firmware |
| D0094 | CDSP on | have | 0013 |
| D0095 | Tell the sensor DSP that the system is awake | unclear | **Silent.** Motorola's tree has the same entry, ours never sets it. The DSP may hold back sensor data. No link to the SLPI crash is shown |
| D0096 | Node for 0095 | unclear | With 0095 |
| D0097 | Second panel | not for oneli | Other panel |
| D0098 | All DSC slices in one packet | not for oneli | Inner panel has one slice, cover panel no DSC |
| D0099 | The same for the second panel | not for oneli | Other panel |
| D0100 | Goodix second source | not for oneli | Own GT9916 node |
| D0101 | USB host | have | 0019, 0026, with USB 3 |
| D0102 | CPU capacities | have | `margay1`/0003, not installed yet |
| D0103 | HFI interrupt clears one bit | have | g01, in3 |
| D0104 | HFI masked at start | have | g02, in3 |
| D0105 | Display clock not changed at start | **need** | Upstream fix. We log `rcg didn't update` for exactly this clock at every start |
| D0106 | Running display PLL not set up again | **need** | Upstream fix, names SM8475. Our driver sets up both display PLLs without looking. Goes with 0105 |
| D0107 | GPU firmware loaded again after a hang | **need** | = g04, applies on `margay1`. Left out on 25 December. Only acts after a hang |
| D0108 | Early DSP messages kept | **need** | **Silent.** Ours drops a message that comes before the driver is ready. 1 cold start in 26 on SM8750 had no battery, USB-C or sensors. No such start is recorded here |
| D0109 | Battery units | not for oneli | Only acts on Xiaomi firmware |
| D0110 | Charger does not wake the system | unclear | Only with suspend, as 0085 |
| D0111 | Decoder voltage | have | iris/0003 has the higher levels |
| D0112 | DSI clock errors passed on | **need** | Today a failed clock is ignored and the registers are written all the same. Low urgency |
| D0113 | Display voltage before clock on wake | not for oneli | **Corrected 26 December:** our 7.3 base has no such gap. `dpu_core_perf_crtc_update()` returns at rate 0 ("going offline"), so the vote stays and genpd restores it. diting runs 7.2 |
| D0114 | Decoder power-off order | have | Our source has the right order |
| D0115 | Decoder bridge reset | **need** | Upstream fix, our function lacks it |
| D0116 | Decoder interrupts | have | iris/0004, identical |
| D0117 | Empty decoder buffers | have | iris/0004, identical |
| D0118 | Decoder power-down | have | iris/0003 |
| D0119 | Decoder second reset | **need** | diting and perpetua 7.4 reset `bus` and `core`, as the vendor tree does. Ours only `bus` |
| D0120 | Encoder page tables | unclear | Only if hardware encoding is wanted, ours is off |
| D0121 | Encoder memory node | unclear | Only if hardware encoding is wanted, ours is off |
| D0122 | Encoder | unclear | Only if hardware encoding is wanted, ours is off |
| D0123 | Encoder H.264 level | unclear | Only if hardware encoding is wanted, ours is off |
| D0124 | Encoder CBR | unclear | Only if hardware encoding is wanted, ours is off |
| D0125 | Decoder session limit | have | iris/0004 |
| D0126 | Decoder memory leak | have | iris/0004, identical |
| D0127 | Decoder work after removal | **need** | Upstream fix. Only when the module is removed, low |
| D0128 | Decoder buffers after an error | **need** | Two kernel warnings after a firmware error, low |
| D0129 | Four 4K sessions at most | have | iris/0003 |
| D0130 | Decoder start during an error | **need** | **A second open in that moment reset the whole phone on diting.** Our code is the same |
| D0131 | Encoder key frames | unclear | Encoder is off |
| D0132 | PCIe0 without L0s | have | `margay1`/0004, not installed yet |
| D0133 | Brightness only while the panel is on | **need** | The idea, not the patch: both our panel drivers send brightness without looking first, the inner one only checks a flag afterwards. On diting that led to clock errors at the next wake |
| P e02a3178 | Board binding | not for oneli | pong |
| P f313b113 | TLMM binding | have | Fallback to SM8450, as they do now |
| P 779582b2 | Own TLMM driver | not for oneli | Taken out again by them in 85125874 |
| P fb545a43 | 850 MHz from GPLL3 | have | In the base |
| P 56b64763 | UFS 850 MHz | have | In the base. Voltage for it: see M3 |
| P 7ee1f5e3 | cpufreq blocklist | **need** | = diting 0002 |
| P 971cf274 | FastRPC polling | **need** | One line, SM8450 has it, we do not match. Faster DSP calls, only for DSP programs |
| P 97741277 | pd-mapper | have | In the base |
| P e04195cc | UBWC | have | In the base |
| P 6670e6c2 | DSI PHY binding | have | Driver present |
| P 160e948c | DSI PHY 4.3.2 | have | cover-display/0001 |
| P f509a95e | Display bindings | not for oneli | Names only, SM8450 names work |
| P cb628a7a | DSC max QP | not for oneli | Replaced by 85125874, inner panel has its own values |
| P 4ab7e23e | Display block power cycle | have | inner-display/0005 |
| P 1bd3f324 | Panel binding | not for oneli | Other panel |
| P 51a31587 | Panel driver | not for oneli | Other panel |
| P 668ea555 | Wi-Fi amplifier rail, binding | **need** | See M5 |
| P 6502770b | Wi-Fi amplifier rail, driver | **need** | See M5 |
| P 6798cd65 | eUSB2 binding | have | In the base |
| P 68ae77d8 | SoC tree | have | Same nodes |
| P 65d0e4fa | pong board | not for oneli | pong |
| P 360dd043 | GPU on | have | 0012 |
| P 21b0fecc | Wi-Fi and Bluetooth nodes | have | Own nodes |
| P 3eb7787a | DSPs and battery | have | 0013 and base |
| P b61adc9b | Wi-Fi amplifier rail, node | **need** | See M5. Their 2.2 V must not be copied |
| P 52200c65 | Quiet boot | not for oneli | Boot text, pong |
| P 88ef6a00 | pong device | not for oneli | pong |
| P 90209a83 | Config: clocks and PHY built in | not for oneli | Our modules load in fixed order from the RAM disk |
| P 8dd73741 | Vibration motor | not for oneli | AW86927 on pong. Motorola has an own haptics file, not looked into |
| P 8deeed93 | Vibration driver | not for oneli | With 8dd73741 |
| P 4968c5e8 | Speakers | not for oneli | TFA9873 |
| P fed26da5 | Speaker driver | not for oneli | TFA9873 |
| P 7a69779a | Modem | other round | Cellular |
| P 0cb632f3 | USB-C connector | have | 0019, same GPIO 91 |
| P 85125874 | Review changes | not for oneli | Panel and TLMM of pong, DSC flag only for that panel |
| P c10f73e6 | Console | not for oneli | pong |
| M1 | CPU asks for memory speed: `qcom,memlat`, `qcom,dcvs`, `bwmon` | **need** | **Silent, first in line.** Motorola raises L3, system cache and RAM with the CPU clock (RAM 547 to 3196 MHz). Our tree has no such vote at all: no CPU OPP table, no L3 node, no bandwidth monitor. Mainline has it for SM8550, SM8650 and others, not for SM8450. diting and perpetua lack it too. If Linux has released the start votes, the CPU runs on slow memory; if not, memory runs at full speed all the time. Needs blocklist 0002 first |
| M2 | GPU asks for memory speed: `qcom,bus-table-ddr` | **need** | **Silent.** Known since 22 December: the driver always sends level 0. g10 and g11 are ready and apply on `margay1`. Held back because of heat |
| M3 | Core voltage (CX) for storage, USB and PCIe clocks | **need** | **Silent.** Motorola's clock driver asks for TURBO_L1 for UFS at 850 MHz and NOM for USB at 200 MHz. Our GCC node has no `power-domains`, so nobody asks for them. perpetua's current 7.4 branch has `power-domains = <&rpmhpd RPMHPD_CX>`. That line alone secures only the lowest level, UFS needs its own request. Today the running display holds CX up indirectly. Phone notes say the start votes are released (`state_synced` 1) |
| M4 | `dma-coherent` on PCIe0, USB, serial buses with their DMA, crypto | **need** | **Silent.** Motorola has it on all of them, mainline SM8550 on the first three. Ours only on UFS, IOMMUs, SD and decoder. Without it the CPU cleans the cache for every Wi-Fi and dock transfer. Start with PCIe0 and USB. No symptom recorded, no speed ever measured |
| M5 | Wi-Fi transmit amplifier: `qcom,vreg_ipa = "s3e"` | **need** | **Silent, and corrects our note of 16 December** ("no evidence that oneli uses S3E"). It is in `cape.dtsi`, no oneli file removes it, Motorola's Wi-Fi driver switches it on. Our tree does not have S3E. On pong frames were received but sent ones got lost. Reception works here; weak sending was never tested. **Voltage unknown:** Motorola's file only gives 0.3 to 2.352 V. Read it from the stock system, do not guess |
| M6 | `sleepstate` for the sensor DSP | unclear | See diting 0095 |
| M7 | `capacity-dmips-mhz` | have | `margay1`/0003 |
| M8 | `dynamic-power-coefficient` 100, 257, 509 | unclear | Left out on purpose, energy model stays off (queue item 7) |
| M9 | `qcom,no-l0s-supported` | have | `margay1`/0004 |
| M10 | GPU clock protection: `qcom,acd-level` | unclear | Known, off. We run up to 900 MHz without it |
| M11 | GPU: `qcom,cx-level` per step | unclear | Motorola ties CX to each GPU step, TURBO_L1 at 900 MHz. Our driver sends "no dependency". Whether the GPU firmware makes up for it is not known. Same subject as M3 |
| M12 | CPU 0/1 and 2/3 share their L2 cache | unclear | Our tree gives each its own. Slightly wrong placement of tasks at most |
| M13 | IOMMU prefetch: `qcom,actlr` | unclear | Display equal. GPU 0x32B, ours 0x303. Decoder 0x103, ours nothing. Speed only, small |
| M14 | UFS encryption block clock up to 850 MHz | unclear | Ours never sets it, it stays as the bootloader left it. perpetua 7.4 gives it steps up to 300 MHz. Can limit storage speed |
| M15 | UFS clock 850 MHz and bus votes | have | Same rate, same table in the driver |
| M16 | USB `super-speed-plus` | unclear | Ours is held at 5 Gbit/s. Only matters with a faster dock |
| M17 | USB link power settings (`is-utmi-l1-suspend`, `hird-threshold`, `has-lpm-erratum`) | unclear | Missing here, present in mainline SM8550. No fault seen that points to them |
| M18 | Wi-Fi bus votes by traffic | unclear | Motorola asks for up to 1555 MHz RAM or more at high traffic, ours for a fixed 500 MB/s. Settled by M1 to a large part |
| M19 | CPU pause and RAM limit when hot | unclear | We rely on the chip's own limit at 95 C. perpetua 7.4 adds CPU cooling at the 90 and 95 C trips. Decide together with the missing case limit |
| M20 | Idle states | have | All four, same times and values |
| M21 | System cache table (`cape-llcc`) | have | Same as SM8450 except one modem entry |
| M22 | Blocked GPIOs 28-31, 36-39 | have | Same |
| M23 | Modem, IPA, memshare | other round | Cellular |
| M24 | EVA, secure processor, guest VM, SD slot, CoreSight, dumps | not for oneli | No driver, no use or no hardware here |

## Compared

- **Ours:** `margay1` recipe at `2d8041f8`, all 77 patches on `Drzet/linux` `6ae44419`, and its flattened device tree. Installed is in3, without D0102 and D0132.
- **diting** `e6dca265`, 133 patches. **perpetua PR 29** `c10f73e6`, 36 commits. For M3, M14 and M19 also perpetua 7.4 `0b570255`.
- **Motorola** `kernel-devicetree` `90fa7be1`: `cape.dtsi`, `waipio.dtsi` and the files they include for CPU, memory, GPU, PCIe, USB, UFS, IOMMU, serial buses and heat. Clock voltages, cache table and Wi-Fi amplifier: `kernel-msm` `9511d6b2`.
- Memory scaling in mainline: [SM8550](https://lkml.iu.edu/2603.3/13612.html), [SM8650](https://patchwork.kernel.org/project/linux-pm/patch/20250211-topic-sm8650-ddr-bw-scaling-v2-3-a0c950540e68@linaro.org/mbox).

## Limits

- The Motorola part was compared by reading, node by node, not by a program. Display, camera, audio and PMIC files were not part of it. A missed property is possible.
- Motorola's tree is the Android 12 release. The phone's own Android 14 tree was not at hand, S3E should be confirmed there.
- "Applies" was checked with `git apply --check` for D0082, D0090, D0105 to D0108, D0112, D0113, D0115, D0127, D0128, D0130, g04, g05, g10 and g11. Nothing was compiled.
