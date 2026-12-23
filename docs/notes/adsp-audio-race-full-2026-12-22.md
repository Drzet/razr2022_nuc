# oneli: ADSP audio probe race (boot-time reset) - handoff

> Full text of the handoff summarised in [oneli-adsp-audio-race.md](../handoffs/oneli-adsp-audio-race.md), copied from the Claude project on 22 December 2026, unchanged except for this note.
> **Result since then:** the owner tested 0031-0034 with audio allowed on 22 December, 00:30. The phone still looped, so they are not the fix. The audio stack is now left out of the default build (e929714).
> **Caution:** the timeline and `panic_on_oops` arguments below are questioned in [the reset-loop review](reset-loop-review-2026-12-22.md), sections 1 and 2.

Date: 2026-12-22. Offline work, no device access. Branch `claude/oneli-adsp-race`
(based on `claude/native-shell` @ 740332a). Nothing was pushed from the session
that prepared this; patches are in `tools/native-shell/patches/`.

Labels: **[VERIFIED]** = read in source or confirmed in the upstream tree,
**[COMPILED]** = built, **[INFERRED]** = hypothesis, not proven.

## Bottom line

Our base (`Drzet/linux` 6ae444199945, 7.3.0-rc6 based) is missing three small
upstream fixes and one not-yet-merged upstream fix, all in the exact window
where the ADSP's GPR services come up and q6apm/q6prm probe. Four patches
(0031-0034) carry them. They close real races in that window. **Nothing
here proves they stop the reset.** The owner test below is what decides it.

## What the patches are

Apply in this order, after the default `PATCHES` list. `build-lynx.sh` applies
them with `git apply`; try with
`EXTRA_PATCHES="0031-q6apm-q6prm-guard-callbacks-before-drvdata.patch 0032-q6apm-clear-g_apm-on-remove.patch 0033-q6dsp-lpass-clocks-drvdata-before-register.patch 0034-apr-publish-gpr-callback-before-probe.patch"`.
The default list is untouched; the integrator decides about merging.

| # | Patch | Origin | Upstream status |
|---|---|---|---|
| 0031 | q6apm/q6prm: guard callbacks until probe data is ready | upstream `ef7062864c`, Mohit Sharma / Ajay Kumar Nandam, Mark Brown tree, Oct 2026 | merged, in upstream master (Oct 2026) [VERIFIED] |
| 0032 | q6apm: clear `g_apm` on driver removal | upstream `be2172758f`, Ajay Kumar Nandam, Sep 2026 | merged [VERIFIED] |
| 0033 | q6dsp-lpass-clocks: set driver data before registering clocks | upstream `bd6e011c81`, yzddMr6, Nov 2026 | merged [VERIFIED] |
| 0034 | apr: publish GPR callback before client probe | **own implementation**, same approach as patch 2/2 of Mohit Sharma's series, [lore](https://lore.kernel.org/r/20261022144130.2443667-3-mohit.sharma@oss.qualcomm.com) | **not merged** as of master `ce2a5e4` (2026-12-21) [VERIFIED] |

0031-0033 are straight `git format-patch` exports of the upstream commits
(author, sign-offs and links kept). 0034 is marked as an adaptation in its
commit message; its upstream text could not be fetched from this session (lore
blocks the fetch tool). Swap it for the upstream patch when it is available;
behaviour should be the same. 0034 needs 0031 first.

Optional, not in the list: `optional/0035-apr-clean-up-failed-service-registrations.patch`
(upstream `bb5c846a74`, Hongyan Xu). Fixes a stale IDR entry when service
registration fails. Applies on top of 0034 [COMPILED]. Not tied to this
symptom.

## Why these, and what the base already has

Checked against the actual base source, and against upstream master
`ce2a5e4` (v7.5-rc1 development, 2026-12-21):

- **Callback installed after probe** [VERIFIED in base and in upstream master].
  `apr_device_probe()` sets `svc.callback` only after `adrv->probe()` returns.
  `apm_probe()` sends `APM_CMD_GET_SPF_STATE` and waits up to 5 s
  (`audioreach_send_cmd_sync`, `5 * HZ`), but the reply is dropped because no
  callback exists yet. So the wait always times out. This is the
  omnipha/linux-qualcomm-sm8450 issue #99 / cupid-linux "GPR callback before
  probe" lead. Fix: 0034.
- **Callback before drvdata** [VERIFIED]. Once 0034 publishes the callback
  early, `apm_callback()`/`prm_callback()` can run before q6apm's state is
  initialised. In the base, `dev_set_drvdata()` is the first thing in
  `apm_probe()`, before the mutex and wait queue exist. Fix: 0031 (publish
  drvdata last, ignore packets while it is NULL). Always apply 0031 with 0034.
- **`g_apm` dangling after remove** [VERIFIED]. `q6apm_is_adsp_ready()`
  (called from `prm_probe()`) dereferences `g_apm`; `apm_remove()` never
  cleared it. Fix: 0032.
- **Clock controller drvdata set after clocks registered** [VERIFIED].
  `q6dsp_clock_dev_probe()` calls `dev_set_drvdata()` last, after
  `devm_clk_hw_register()` and the clock provider. Upstream reported a NULL
  dereference in `clk_vote_q6dsp_block()` when a consumer prepares a q6prm
  clock in that window. Fix: 0033. [INFERRED] whether anything on oneli
  consumes those clocks in the failing boots (the DT leaves the audio macros
  disabled).
- **Already in the base, no action:** the `q6apm_graph_callback` NULL buffer
  check (CVE-2026-72257, upstream `2e9261761b`); the `q6apm_is_adsp_ready()`
  helper and the `-EPROBE_DEFER` check in `prm_probe()`; the remove-ordering
  fix `d6db827b43` ("Fix q6apm remove ordering during ADSP stop and start",
  `remove_order` lines present).
- **Not carried on purpose:**
  - PDR "ack order" (cupid-linux): `pdr_interface.c` is byte-identical between
    base and upstream master. The code already acks after the status callback
    (clients release resources first). I found no upstream change for it and
    nothing in this symptom points at PDR. The cupid patch text was not
    inspected (its README gives no hashes or diffs).
  - SPF-readiness polling (cupid-linux/omnipha): no upstream equivalent. With
    0034 the existing single `GET_SPF_STATE` exchange works, so polling should
    not be needed. Revisit only if the DSP is genuinely not ready at probe.
  - Srinivas Kandagatla's May 2026 "soc: qcom: apr: improve RX processing"
    series (per-service RX work items): not in upstream master's `apr.c`.
    A tester reported a `graph_callback` crash with it applied, so I did not
    take it.
  - `q6afe` clock-vote response fix (`f3c7bee984`): q6afe is APR-only; SM8475
    uses GPR. Irrelevant here.

## Does this explain a crash with no sound card? [INFERRED]

- Timeline fit: GPR services added at 11.45 s; a 5 s `GET_SPF_STATE` timeout
  ends at about 16.45 s; the last journal line is at 16.7 s. That is
  suggestive, not proof.
- The patches that change behaviour are 0034 (removes the dropped-reply
  timeouts) and 0031/0033 (remove NULL-dereference windows once replies are
  delivered). A NULL dereference in this path would be a kernel oops; with
  `panic_on_oops`, the board restarts with `powerup_reason=0x4000` and, with
  no console capture and `qcom_dload_mode.name=none`, leaves no pstore. That
  matches the observed signature, but a different kind of reset (e.g. an
  ADSP/NoC fault) would look the same.
- Having no sound-card DT node does not stop this: the GPR services still
  appear, q6apm/q6prm still probe, and `prm_probe()` calls
  `q6apm_is_adsp_ready()`.

Observed in the code but **not patched** (no upstream fix, not shown to be
involved): `gpr_do_rx_callback()` leaves `resp.payload` unset for header-only
packets while `apm_callback`/`prm_callback` read `payload` without a size
check; `apr_rxwq()` walks `rx_list` without `rx_lock` (deletes under it); the
service lookup uses `svc` after dropping `svcs_lock`. If the loop survives
these patches, these are the next suspects.

## Compile status

[COMPILED] on the base tree, `ARCH=arm64 LLVM=1` (clang 18), arm64 defconfig
plus `QCOM_APR`, `SND_SOC_QDSP6*` as modules: `apr.o`, `q6apm.o`, `q6prm.o`,
`q6dsp-lpass-clocks.o` build with `W=1` and no warnings, with 0031-0034 and
also with 0035. Modules were not linked and nothing was booted. Patches apply
in order with `git apply` on 6ae444199945.

## Owner test plan

1. Build with the four patches (`EXTRA_PATCHES` as above) and flash the image.
2. Remove the workaround: delete `/etc/modprobe.d/oneli-no-adsp-audio.conf`
   (the `install <mod> /bin/false` lines).
3. Push the **full** module set (the 421-module set, not the 68 boot subset).
4. 5 cold boots, then 3 reboots. Count resets before ~35 s.
5. On each boot: `lsmod | grep q6apm`, and
   `journalctl -b | grep -E 'qcom-apm|qcom-prm|GET_SPF|CMD timeout'`. The
   expected change is that the `CMD timeout for [1001021]` lines are gone.
6. After any loop: `journalctl -b -1` and the bootreason in
   `/proc/bootconfig`, and send both with the build id.
7. If it still loops: keep 0031-0034 and bisect modules one at a time, in
   this order: `q6prm_clocks`, `q6apm_lpass_dais`, `q6apm_dai`,
   `snd_q6dsp_common`, `snd_q6apm`, then `soundwire_qcom`. That tells us
   which child probe is the trigger.
8. If it is clean 5/5 + 3/3: report that, and the integrator can decide on
   the default list. Do not call it fixed on fewer boots; the loop was
   intermittent.

## Constraints kept

No push to `main`; default `PATCHES` list unchanged; no firmware or private
identifiers in the patches or this note.
