# Review: `margay1` · Astra, 25 December 2026

Delivery `claude/margay` `2144cdef`, recipe `4e126e4b`. **Accepted as it stands. The build waits for one addition, 0005 (camera rotation, see the queue), so that one build carries everything.**

## Checked
- Patch 0001 read in the full patched source of `msm_gpu.c`, `a6xx_preempt.c`, `a6xx_gpu.c`: `next_ring` cannot change while the state is FAULTED, the power user is taken and given back in the new path, an ordinary hang takes the old path, the following job is not given up in place of a finished one.
- Repeated on the real base `6ae44419`: `make-trees`, `test-switch`, `test-panel`, `test-checks`, `test-recipe`, `test-tools`, `test-trial` (110 cases), all pass.
- Ten own changes to the recipe, all refused: g01 left out, extra setting in in3, changed default patch, `build-combined.sh`, `build-lynx.sh`, trim settings, `init.c`, `oneli-up`, an audio driver switched on, an energy coefficient in 0003.
- 0003 has the content of diting 0102.

## Decisions on the handoff's questions
1. Build: after 0005. 2. Giving up the waiting job: accepted. 3. The extra brightness line in 0002: accepted. 4. DP sound and loudspeaker runs come before the installation. A RAM start of margay1 may come earlier, it leaves in3 installed. 5. g04 and g05 stay out.

## Not shown
Whether 0001 repairs a real failed switch on the phone: it cannot be provoked. No image has been built.

## Addition 0005, 26 December: accepted, build released
`fc73455`, recipe `6e13ae17`. Only the two rear cameras change, 90 to 270. `test-checks`, `test-recipe` (on the real base) and `test-tools` pass, `test-trial` with the new question is the agent's result. **Released in `2d8041f8`: one build on cat5, one RAM start. Not `boot_a`.** The build uses its own folder and only copies in3's.
