# What slow memory saves: measured on 30 December 2026, 23:42

`margay4-paired`, [`measure`](../../tools/native-shell/optional/memory-speed/README.md) from `3054cc77`. Screen off, Wi-Fi saving on, flip pack off, no cable, battery 46 %. Two times five minutes.

| | Full speed | After the release |
|---|---|---|
| Current | **173 mA** | **132 mA** |
| By the minute | 203 175 155 189 146 | 137 132 128 120 145 |
| Processor busy | 1.7 % | 1.6 % |
| Memory asleep | 50 % | 50 % |
| Memory awake | 3196 MHz | 1555 MHz |

**41 mA less, 24 %.** Above the limit of 15 mA: step 2 goes on.

- **How sure:** the minutes at full speed differ by 57 mA, after it by 25. The saving is there, its size is rough: about 10 to 70 mA [INFERRED from the scatter]. It is measured again with the new kernel.
- **The script said `NO RESULT`.** It counted sleep as "not at full speed". Corrected, it counts only the time awake.
- Both waiting interconnects were released, `interconnect-1` and `1700000`. After the restart memory was at full speed again.
- **1555 MHz does not come from a request that Linux made** (owner's report, 2 s after the release). Asked for: storage 2.9 GB/s while it works, USB 2.5 GB/s always, Wi-Fi 0.5, display, cameras and decoder nothing. The highest counts, and 768 MHz carries 3.07 GB/s.
  - Memory went to 1555 at once: 2.0 s there, exactly the time since the release. 547, 681, 768, 1017 and 1353 MHz had 0 s since the start of the phone, but until then Linux had asked for full speed.
  - So the firmware skips the steps in between, or another processor in the chip asks too, for example for sound or sensors. Linux sees neither [INFERRED].
- **Clocks of the processor,** in kHz. No boost clocks. The same list as in the tablet's table:
  - 0 to 3: 300000 441600 556800 691200 806400 940800 1056000 1132800 1228800 1324800 1440000 1555200 1670400 1804800 1920000 2016000
  - 4 to 6: 633600 768000 883200 998400 1113600 1209600 1324800 1440000 1555200 1651200 1766400 1881600 1996800 2112000 2227200 2342400 2457600 2572800 2649600 2745600
  - 7: 787200 921600 1036800 1171200 1286400 1401600 1536000 1651200 1766400 1881600 1996800 2131200 2246400 2361600 2476800 2592000 2707200 2822400 2918400 2995200 3187200
