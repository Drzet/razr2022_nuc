# Fold program and GMU patches, review · 25 December 2026 · Astra

## Fold program, `bc042a81`

**ACCEPTED as installed, with one fault to correct.** Basis: the owner's use on in2, the [handoff](https://github.com/Drzet/razr2022_nuc/blob/bc042a817cca9c6a965f9d26cd767adac0c4da65/docs/handoffs/oneli-fold.md), the code. The 47 cases were not repeated here, there is no KWin.

- Read and right: line only read "as is", counts as open until a change was seen, cover on before inner off, inner on before cover off, every end of the program brings the inner screen back.
- **Fault: after an outage of the sensor service, closing is no longer noticed until the program or the phone is restarted.** `watch()` forgets the open GPIO line but does not close it. The next request for the same line is refused as busy, for good, with no new message. Shown here with the real `line()` and `watch()` and a stand-in chip that refuses a second request, as Linux does: closed before the outage is handled, closed after it is not. With the line kept open, both are. Not seen on the phone.
- It fails to the safe side (inner screen stays on), so it stays installed. The tests miss it because they replace `line()`.
- First request ignored, about 1.8 s: accepted, no more work on it.

## Graphics reset on in2, g01 and g02 from `a6cbad15`

**Both ACCEPTED for the next kernel.**

- In our source the HFI interrupt handler clears every bit of the register in which `a6xx_gmu_set_oob()` waits for its answer. g01 leaves the others alone. g02 masks that interrupt while the GMU starts.
- They apply to `a6xx_gmu.c` of 6ae44419 on top of `0011`, the only in2 patch that changes GPU driver files.
- `hfi` 16 without a firmware fault shows that the handler ran without a reason of its own, which is the condition for the race. 12 timeouts fit that number. **It is not proof that each timeout came from it.**
- Not taken: `recovery` (KWin survived the reset), `upstream`, `bus` (adds heat). One change at a time.

**Correction of the fault: ACCEPTED** (`a3e1d356`, installed 25 December 17:39). The line is closed before it is asked for again, `test-line` covers it with the real code. An outage was not provoked on the phone.
