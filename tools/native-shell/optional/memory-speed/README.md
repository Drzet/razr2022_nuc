# Memory speed on demand · [#76](https://github.com/Drzet/razr2022_nuc/issues/76)

[Plan](../../../../docs/evidence/memory-speed-plan-2026-12-30.md). Only its first step is here: **is it worth it?**

`measure` runs on the phone, on the installed kernel, without cat5 and without a cable. About 13 minutes, then the phone **restarts by itself**.

1. Reads and saves the requests, the waiting parts, the processor's clocks and the memory's clock. Switches the flip pack off and Wi-Fi saving on.
2. Screens off. Six minutes as it is, the first one left out. Current of both packs every 5 s.
3. Releases the start requests of the interconnects that still wait, nothing else, and looks whether they are gone.
4. Six minutes with slow memory, counted the same way. Result, restart. The flip pack and Wi-Fi are as before after it.

- **It breaks the rule in [LESSONS](../../../../docs/LESSONS.md) once, on purpose.** Only the restart brings full speed back. A second restart is set before the release, 30 minutes later, in case the program dies.
- Every reading is on the disk before the next step: `/var/lib/oneli-memory/report.txt`. `measure result` shows it after the restart, and whether memory is at full speed again.
- A screen that comes on repeats that half, at most three times. A cable, a missing reading or Ctrl-C ends it without a result. Before the release everything is put back, after it the phone restarts.
- **No result** if the memory's own counters do not show at most 10 % of the time awake at full speed after the release.
- Limit: 15 mA. Below it the work on memory speed stops.

`test-measure` runs it against a pretended phone with its own clock, and checks that wrong versions are noticed. Run on 30 December: [result](../../../../docs/evidence/memory-speed-measured-2026-12-30.md), 41 mA. The kernel for it is [margay6](../margay6/README.md).
