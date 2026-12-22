# oneli: ADSP audio probe race (boot-time reset), handoff

**22 December coordinator update.** The [00:30 trial](https://github.com/Drzet/razr2022_nuc/blob/7f6612e6842626d886f27bbd9b9e4746c4dbce49/docs/native-status.md) with 0031–0034 still looped. The retained tail cannot establish whether the five-second wait completed. The PDR change was absent. The historical exclusion of PDR and test plan below are superseded by the [current queue](../NEXT_TASKS.md) and [section 6](../notes/reset-loop-review-2026-12-22.md). The e929714 baseline lacks APR. Keep the audio investigation separate.

## Claude · PDR preparation (assignment)

- Pin the [section 2 source](https://github.com/Drzet/razr2022_nuc/blob/217f186/docs/notes/sm8475-ports-review-2026-12-22.md), upstream status, authorship and licence. Compare service-up acknowledgement before client notification with 0034's separate GPR callback change. Trace all affected PDR clients, duplicate or failed acknowledgements, lock ordering, service-down and restart handling.
- Prepare an opt-in patch with an unused filename outside the default list. Check application after the exact default series plus 0031–0034 on Drzet/linux 6ae444199945. Verify that the only intended difference is service-up acknowledgement ordering. Preserve service-down handling and recovery. Record diff checks and compile the affected object if the matching tree, config and toolchain are available. Explicitly record any unverified step. A clean apply alone does not establish a working fix.
- Specify matched audio control and candidate recipes, identical config, module staging and recovery settings, plus return to the known baseline. Reuse existing control evidence only if matched. After repeatable cold stability and owner approval, compare service-up, q6apm readiness, Servreg timeouts, resets, battery and charging telemetry. Stop on reset or telemetry loss. No recovery-disable trial is assigned.

## Prepared · 0036 · 22 December (Claude)

**Astra, after review of c78704a: deferred indefinitely** unless evidence supports this failure path. No builds. The recipes below are kept for reference.

**Result.** [`optional/0036`](../../tools/native-shell/patches/optional/0036-pdr-ack-service-up-before-notifying.patch) acknowledges "service up" before notifying clients. It is in no build list. It compiles and does what it says. I now expect little from it, and recommend no trial unless the log check below supports it.

**Why the expectation dropped**

- The idea comes from zeus commit [1681870](https://github.com/Blaze414/postmarketOS-zeus/commit/1681870622753147d88ad3f349b3fa10a7cd46e5). Minutes later the same author found in [3fc35ca](https://github.com/Blaze414/postmarketOS-zeus/commit/3fc35ca0c83083180c0553c4993c6d8ec08a76bc) that the ADSP had answered after 4 ms and Linux had dropped the reply. 0034 fixes that, so the callback should no longer be slow.
- realme's SM8450 port has working ADSP audio with the unmodified PDR driver.
- Only an indication is acknowledged. If the audio domain is already up when `apr` registers, `pdr_notifier_work()` starts the clients and no acknowledgement exists. The patch then changes nothing. On oneli the ADSP starts in the ramdisk and `apr` loads later in Debian, so this path is likely [INFERRED].

**Provenance**

- Upstream acknowledges last on purpose since 72fe996f9643 (Sibi Sankar, 2020), so that clients release resources before a domain goes *down*. `pdr_interface.c` is identical in our base and current mainline (7.4). I found no pending upstream change for the "up" case in one search of the lists.
- Idea by YusufAlZadid. The zeus and cupid repositories have no licence file, their kernel packages say GPL-2.0-only. 0036 is written for this tree, not copied, GPL-2.0 like the file it changes.

**Difference from 0034:** 0034 installs the GPR reply callback before probe, in `apr.c`. 0036 moves the PDR acknowledgement, in `pdr_interface.c`. They are independent.

**Trace [SOURCE]**

| Topic | Finding |
|---|---|
| Clients | `apr` for `msm/adsp/audio_pd`. `pmic_glink` for the charger domain, so battery and charging use this code. `qcom-ngd-ctrl` has no node in our DTB |
| Client effect | `pmic_glink` only updates state under its own lock. Its order changes too, with no wait involved |
| Duplicates | Each indication is acknowledged exactly once, before or after |
| Failed acknowledgement | Return value ignored, as before. The callback still runs |
| Locks | Sent with no PDR lock held, as before |
| Down, early down, other states | Unchanged, callback first |
| Down while clients are still starting | Ordered queue, handled after the "up" callback, as before |
| Restart | `pdr_restart_pd()` and remoteproc recovery untouched |
| Not covered | `pdr_notifier_work()` holds `list_lock` while clients probe. An indication arriving then waits for that lock, so its acknowledgement is still late |

**Checks**

| Check | Result |
|---|---|
| 18 default patches, 0031-0034, 0036 on 6ae444199945 | All 23 apply in order. 0036 also applies after 0035 |
| Diff against the control | One file, one function, 10 lines added, 1 removed |
| Compile, clang 18, W=1, no warnings | `pdr_interface`, `qcom_pdr_msg`, `apr`, `pmic_glink`, `q6apm`, `q6prm`, `q6dsp-lpass-clocks`, `qcom-ngd-ctrl` |
| Machine code, control against candidate | Only `pdr_indack_work` differs. The other seven objects are identical |
| Real function run with stubs | "Up" acknowledged first, all other states last, once each, also when sending fails, no lock held |
| Not verified | Exact producer config: a labelled stand-in from the same recipe was used. No GCC build, no module link, no full image, no hardware |

**First check, no build**

```sh
python3 tools/native-shell/diag/bootlog.py --audio ~/oneli/private/journal-*.json.gz
```

| In a failed audio boot | Meaning |
|---|---|
| `PDR: Indication received from msm/adsp/audio_pd` before `Adding APR/GPR dev` | The acknowledged path was used. 0036 could matter |
| `Adding APR/GPR dev` without that line | Already up at registration. 0036 changes nothing there |
| `Servreg ack timedout` in a fatal error | Direct support |
| None of these | Inconclusive, the tail may be missing |

**Matched builds, only after cold starts are stable and the owner agrees.** Same host, same checkout, only 0036 differs.

```sh
# control
EXTRA_CONFIG="CONFIG_QCOM_APR=m CONFIG_SND_SOC_QDSP6=m CONFIG_SND_SOC_SM8250=m CONFIG_SOUNDWIRE_QCOM=m" EXTRA_PATCHES="0031-q6apm-q6prm-guard-callbacks-before-drvdata.patch 0032-q6apm-clear-g_apm-on-remove.patch 0033-q6dsp-lpass-clocks-drvdata-before-register.patch 0034-apr-publish-gpr-callback-before-probe.patch" bash tools/native-shell/build-combined.sh
# candidate
EXTRA_CONFIG="CONFIG_QCOM_APR=m CONFIG_SND_SOC_QDSP6=m CONFIG_SND_SOC_SM8250=m CONFIG_SOUNDWIRE_QCOM=m" EXTRA_PATCHES="0031-q6apm-q6prm-guard-callbacks-before-drvdata.patch 0032-q6apm-clear-g_apm-on-remove.patch 0033-q6dsp-lpass-clocks-drvdata-before-register.patch 0034-apr-publish-gpr-callback-before-probe.patch optional/0036-pdr-ack-service-up-before-notifying.patch" bash tools/native-shell/build-combined.sh
```

- These lines restore the audio options that the default trim list removes. Checked with the stand-in base: same config as before the audio was dropped.
- Both builds have the same release name and overwrite the same module files. After each build copy the image, `modules-*.tar`, `modules-*.id` and `~/oneli/linux-ncm/out/.config` to its own folder. The two configs must be identical.
- `pdr_interface` is also in the ramdisk. Flash the image and push its own modules together, then check the module stamp in the `cold-control status` output.
- The 00:30 result is not a matched control: its image and module stamp are not recorded and its times are receipt times.
- Compare service-up, q6apm readiness, Servreg timeouts, resets, battery and charging readings. Recovery stays enabled. Stop on a reset or lost battery data.
- Return: flash the baseline image, push its modules, confirm the stamp.

## Historical record

Date: 2026-12-22. Prepared offline by a Sonnet session on `claude/oneli-adsp-race`. That session could not push, so the integrator (Claude) re-created patches 0031–0034 from the project copy (`claude/adsp-race-branch.patch`) and committed them here. The [full handoff text](../notes/adsp-audio-race-full-2026-12-22.md) is in docs/notes. The optional 0035 (apr: clean up failed service registrations, upstream bb5c846a74) is kept in `tools/native-shell/patches/optional/`, not in any build list.

**Integration check (Claude, 22 Dec):** all 18 default patches, then 0031→0034, apply in order on Drzet/linux 6ae444199945 (`git apply`, verified). The default PATCHES list is unchanged. 0033's commit message is trimmed (full text at its Link); code and authorship are unchanged.

## Bottom line

The base is missing three small upstream fixes and one not-yet-merged upstream fix, all in the window where the ADSP's GPR services come up and q6apm/q6prm probe. **Nothing proves yet that they stop the reset.** The owner test decides.

| # | Patch | Origin | Upstream |
|---|---|---|---|
| 0031 | q6apm/q6prm: guard callbacks until probe data is ready | ef7062864c (Mohit Sharma / Ajay Kumar Nandam) | merged (Oct 2026) |
| 0032 | q6apm: clear `g_apm` on driver removal | be2172758f (Ajay Kumar Nandam) | merged |
| 0033 | q6dsp-lpass-clocks: set driver data before registering clocks | bd6e011c81 (yzddMr6) | merged |
| 0034 | apr: publish GPR callback before client probe | **own implementation**, same approach as patch 2/2 of Mohit Sharma's "Fix GPR probe race" series ([lore](https://lore.kernel.org/r/20261022144130.2443667-3-mohit.sharma@oss.qualcomm.com)) | not merged as of v7.5-rc1 dev (ce2a5e4) |

0034 needs 0031 first.

## Why

- `apr_device_probe()` installs `svc.callback` only after `adrv->probe()` returns. `apm_probe()` sends `APM_CMD_GET_SPF_STATE` and waits 5 s, but the reply is dropped because there is no callback yet, so the wait always times out (omnipha#99, cupid-linux "GPR callback before probe"). Fixed by 0034.
- Once the callback is early, `apm_callback()`/`prm_callback()` can run before drvdata exists. Fixed by 0031 (publish drvdata last; ignore packets while it is NULL).
- `g_apm` dangles after remove (0032). Clock drvdata is set after the clocks are registered (0033).
- Already in the base: CVE-2026-72257 graph_callback NULL check; `q6apm_is_adsp_ready()` + `-EPROBE_DEFER` in `prm_probe()`; remove-ordering fix d6db827b43.
- Deliberately not taken: PDR ack order (pdr_interface.c identical to upstream master); SPF readiness polling (no upstream equivalent, unneeded with 0034); the May 2026 apr RX rework (not merged; a tester reported a crash with it).

**Timeline fit [INFERRED]:** GPR services appear at 11.45 s, a 5 s timeout ends at about 16.45 s, and the failed boot's last journal line is at 16.7 s. Bootreason `reboot` / powerup_reason 0x4000 fits an oops → panic → restart with no pstore, but an ADSP/NoC fault would look the same.

Next suspects if the loop survives (unpatched, no upstream fix): `gpr_do_rx_callback()` leaves `resp.payload` unset for header-only packets; `apr_rxwq()` walks `rx_list` without `rx_lock`; the service lookup uses `svc` after dropping `svcs_lock`.

## Historical owner test plan · superseded

1. Build: `EXTRA_PATCHES="0031-q6apm-q6prm-guard-callbacks-before-drvdata.patch 0032-q6apm-clear-g_apm-on-remove.patch 0033-q6dsp-lpass-clocks-drvdata-before-register.patch 0034-apr-publish-gpr-callback-before-probe.patch"` with the usual build command. Flash it and push the full (421) module set.
2. Remove the workaround `/etc/modprobe.d/oneli-no-adsp-audio.conf`.
3. 5 cold boots, then 3 reboots. Count resets before ~35 s.
4. Each boot: `lsmod | grep q6apm`; `journalctl -b | grep -E 'qcom-apm|qcom-prm|GET_SPF|CMD timeout'`. Expected: no `CMD timeout for [1001021]`.
5. After any loop: `journalctl -b -1` and the bootreason in `/proc/bootconfig`.
6. Still looping: keep 0031–0034 and bisect `q6prm_clocks`, `q6apm_lpass_dais`, `q6apm_dai`, `snd_q6dsp_common`, `snd_q6apm`, `soundwire_qcom` one at a time.
7. Call it fixed only after 5/5 + 3/3.
