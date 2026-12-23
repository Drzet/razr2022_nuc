# Integration decisions · 23 December 2026

**Owner requirement. Include flip battery monitoring in the next integrated build. No further sustained load until monitoring works on the installed system.** This includes long playback, the Lynx streaming matrix, GPU benchmarks and stress tests. A successful build or a running service alone cannot clear this condition.

## Evidence

- Installed desktop last reported on A: Iris2 `oneli-shell-2ccb7fe8.img`, 400 matching modules and guarded PID 1. [Hardware results](https://github.com/Drzet/razr2022_nuc/blob/0ea4f67cca37aaed00b468d36ff8548fc03d1d3c/docs/handoffs/oneli-iris-run-2026-12-22.md). Direct, reopened and VA-API HEVC 8-bit decode passed on both 300-picture 1080p60 clips. This does not establish live 60 FPS. Packaged Moonlight showed 26.1 of 26.3 FPS with a clean picture by eye and screenshot. Firefox drops, Vivaldi colour, HEVC Main10, live HEVC, latency and the prior freeze remain open.
- [Flip diagnostic](https://github.com/Drzet/razr2022_nuc/blob/324c14c2f97c459cd3883669d39f760e5fb1e030/docs/handoffs/oneli-flipdiag-runbook.md) ran from RAM, 138 samples in 461 s. Flip current was 0 mA through both USB connections and the unplugged interval. Enable line low, charge bit off, no observed ADSP setting change. Main current stayed negative on cat5 despite “Charging”. Earlier docked Debian reported +553 mA. Different systems and supplies preclude attributing this difference to the cable alone.
- Owner correction: **39.6 °C was the initial reading after docked decode, shutdown and diagnostic boot**. It fell to 36.6 °C. The temperature during decoding is unknown. Motorola's 40 °C CPU policy uses an Android surface estimate. A plateau alone cannot establish autonomous regulation. Compare requested and measured clocks under comparable demand with hardware limits, pack current and temperatures. A sum of Linux cooling states cannot identify firmware throttling.
- [Package P §2a](https://github.com/Drzet/razr2022_nuc/blob/324c14c2f97c459cd3883669d39f760e5fb1e030/docs/handoffs/oneli-pack-telemetry.md) accepted for integration. [Run 51238994526](https://github.com/Drzet/razr2022_nuc/actions/runs/51238994526) passed kernel and collector jobs. Collector log confirms 324c14c2, 15 pack tests, six watcher tests and emulated I²C checks. The RAM trial covered bus access. Neither proves normal desktop service operation.

## One integrated candidate

On owner relay, **Thermal owns the combined build recipe and qualification** on a fresh integration branch. P owns the monitor and alert path. Iris supplies the accepted baseline. One shared handoff and one build once the inputs are ready. No independent P image. Keep the default build unchanged.

1. Start from [Iris integration ecbc3669](https://github.com/Drzet/razr2022_nuc/tree/ecbc366908627da59b680eda6601bbbe78c84060) in [PR 28](https://github.com/Drzet/razr2022_nuc/pull/28), or its reviewed merged equivalent. Preserve Iris patches 0001–0005, DEBUG_KERNEL=y, DMABUF_DEBUG=n, oneli6, the guarded init and existing firmware. Give the candidate a fresh release name and separate module directory.
2. Add [T 683eaece](https://github.com/Drzet/razr2022_nuc/blob/683eaece8a72a1467559638d3c4720fc0c16a172/docs/handoffs/oneli-thermal.md) board thermistors and ADC timeout correction with ADC5 and AMU settings. Add P 324c14c2 **only** `0001-oneli-flip-i2c-bus.patch` and `CONFIG_I2C_CHARDEV=y` on the kernel side. Compose a single explicit patch list and config. Each standalone options.sh replaces both variables, and P's standalone selection includes unrelated 0002 and DEBUG_FS. Do not source them sequentially. Keep thermal control, charging, switches and regulator settings unchanged.
3. Stage `oneli-packs` beside `oneli-flip-watch` in `/usr/local/lib/oneli-packs/`, its systemd unit and the T monitor. Include enablement, removal and rollback in the owner runbook. Verify permissions, adapter identity, dependency loading and a warning visible on the actual desktop. The unit discards stdout and invokes wall for warnings. Check delivery with simulated input offline and a harmless notification during setup. No deliberate heating. Keep one flip reader. Preserve the main-only desktop percentage.
4. Check combined patch targets, final embedded config, DTB, init identity, module archive and release, including ADC module availability. Record actual hashes and exact diff against Iris2. Preserve Iris2 and matching modules as first rollback and retain the older afd7e99b set with its replacement module. No overwriting existing sets. Owner controls deployment.

## Before any sustained load

- On the normal desktop verify fresh, advancing 10 s CSV samples in `/var/log/oneli-flip` for both battery temperatures and currents, flip voltage, capacity, charger state and sensor errors. Verify persistence through a normal service restart, warning delivery and recovery from missing data. An empty field, invalid reading or stale log is not a zero. Confirm the dock, network and short video decode still work.
- Validate board channels at idle and compare both halves with external cool and warm measurements during ordinary use per T. Correlate pack and clock traces by uptime within one boot. Do not claim a measured surface temperature from the estimate. Record the cooling trend after ordinary use.
- Keep sustained work on hold pending review of those results. Stop load on lost or suspect telemetry, unexpected flip charging, a thermal alarm, or 45 °C on either pack or the estimated surface. These are project stop criteria. The logger only warns and cannot enforce them. No charge control or unattended charging clearance follows from this review.

## Other work

- Owner merge queue: [#28](https://github.com/Drzet/razr2022_nuc/pull/28) Iris first for integration, [#25](https://github.com/Drzet/razr2022_nuc/pull/25) CI continuity independently, [#26](https://github.com/Drzet/razr2022_nuc/pull/26) fingerprint runbook only. Verify manual workflows after #25. No branch deletions. No further dedicated cold starts. Profile B state was unrecorded in the six starts.
- Camera 9aba1fb6: preserve the qualified ultrawide set 1d00e18a against fc079727. The installed-image check still names 69a1eefa. Reconcile temporary boot, installed-image verification and return to the actual desktop before any session. No simultaneous fingerprint use. Keep OV50A offline.
- P answered the rail question for fingerprint sensor-info only at unchanged BOB 3.320 V. Retain all five abef9540 patches, full local build, idle desktop, no camera, stop on first failure. Refresh the installed baseline before any owner session. No enrolment or rail change.
- U: passive dock observations only. Queued-data teardown, AUX, lane count and partial hub enumeration are distinct. No deliberate disconnect or dock patches in this candidate.
- G: host tests support a GMU interrupt race. A prolonged freeze remains unexplained. Preserve evidence on recurrence. Defer bandwidth and GMU changes.
- R: source reconstruction matched kernel.config and Module.symvers offline. Apply proposed integration diffs separately after review, with the workflow change after #25. Alpha still needs backup verification, licence, tags, RAM and rescue validation and a clean-install test on expendable hardware. No release approval.

## Branch inventory

All 35 visible branches in Drzet/razr2022_nuc compared with main 58493955 on 23 December. Counts show commits unique to the tip and to main respectively. Ancestry does not determine runtime acceptance or archive coverage. Preserve the [earlier ledger](RECONCILIATION.md) and its tag checks. The documentation branch created for this review is excluded.

| Branch | Tip | Ahead | Behind | Disposition |
|---|---|---:|---:|---|
| `astra/cold-start-review-20261222` | [8b1bf5e7](https://github.com/Drzet/razr2022_nuc/commit/8b1bf5e7002bdefa3dc0458ea6c40ef9f6124c79) | 0 | 25 | In main |
| `astra/coordination-20261222` | [43223520](https://github.com/Drzet/razr2022_nuc/commit/432235202b1ca3f1d4a9728667acd97741a4983f) | 0 | 15 | In main |
| `astra/fingerprint-pid1-20261222` | [7aaf339f](https://github.com/Drzet/razr2022_nuc/commit/7aaf339f042ad9c6e6b5b98a40c4ef126f4b5577) | 6 | 95 | Earlier guarded build |
| `astra/fingerprint-runbook-20261222` | [1da08590](https://github.com/Drzet/razr2022_nuc/commit/1da08590b7ddfb7556afcc5e187507f3cab768f5) | 7 | 95 | PR 26 |
| `astra/oneli-acceleration-status-4af0719` | [6eeaafbe](https://github.com/Drzet/razr2022_nuc/commit/6eeaafbe423a302c176ed25b4f68e297a4dc7e03) | 3 | 95 | Preserve unique history |
| `astra/oneli-boot-recovery` | [33078f74](https://github.com/Drzet/razr2022_nuc/commit/33078f7433cb0ba6443c3d335a9fbb5c992e2ca3) | 0 | 94 | In main |
| `astra/oneli-cat5-build` | [053610c5](https://github.com/Drzet/razr2022_nuc/commit/053610c588a97452f8eced8501103b1e7956bf7a) | 0 | 42 | In main |
| `astra/oneli-ci-continuity` | [765a2677](https://github.com/Drzet/razr2022_nuc/commit/765a2677a52110c7b66ea97449a59e70543899ac) | 1 | 14 | PR 25 |
| `astra/oneli-video-integration` | [e347257b](https://github.com/Drzet/razr2022_nuc/commit/e347257baac4f7b678a8e2cceee32d21889ea63a) | 0 | 47 | In main |
| `astra/oneli-wifi-coordination` | [04acd0c4](https://github.com/Drzet/razr2022_nuc/commit/04acd0c4ac1869758d4ce5dff47985353123a499) | 0 | 98 | In main |
| `astra/pid1-next-wave` | [dbb9b9d8](https://github.com/Drzet/razr2022_nuc/commit/dbb9b9d86a49f105673dcced68c4dcf67a208e69) | 0 | 1 | In main |
| `claude/cold-start-prep` | [3c65e0f8](https://github.com/Drzet/razr2022_nuc/commit/3c65e0f8fb5c303c55a6620f29454fe39a1ee3eb) | 0 | 21 | In main |
| `claude/dock-reliability` | [08393560](https://github.com/Drzet/razr2022_nuc/commit/08393560d1937f2927f3d9090fc11ba6722af19e) | 2 | 1 | [U offline](https://github.com/Drzet/razr2022_nuc/blob/08393560d1937f2927f3d9090fc11ba6722af19e/docs/handoffs/oneli-dock-reliability.md) |
| `claude/gmu` | [a6cbad15](https://github.com/Drzet/razr2022_nuc/commit/a6cbad15c7e292fc2cad4c12ad90496023bcbad6) | 3 | 1 | [G offline](https://github.com/Drzet/razr2022_nuc/blob/a6cbad15c7e292fc2cad4c12ad90496023bcbad6/docs/handoffs/oneli-gmu.md) |
| `claude/handoff-delay` | [7bee04e0](https://github.com/Drzet/razr2022_nuc/commit/7bee04e0108edd2349dc249dc4691dfbc6c863e6) | 0 | 30 | In main |
| `claude/init-handoff-race` | [cbeed37f](https://github.com/Drzet/razr2022_nuc/commit/cbeed37fe52287c2cf9a9feff7616e69f5f28fd8) | 0 | 10 | In main |
| `claude/iris-build` | [0ea4f67c](https://github.com/Drzet/razr2022_nuc/commit/0ea4f67cca37aaed00b468d36ff8548fc03d1d3c) | 42 | 10 | [Hardware evidence](https://github.com/Drzet/razr2022_nuc/blob/0ea4f67cca37aaed00b468d36ff8548fc03d1d3c/docs/handoffs/oneli-iris-run-2026-12-22.md) |
| `claude/iris-integration` | [ecbc3669](https://github.com/Drzet/razr2022_nuc/commit/ecbc366908627da59b680eda6601bbbe78c84060) | 7 | 0 | [PR 28](https://github.com/Drzet/razr2022_nuc/blob/ecbc366908627da59b680eda6601bbbe78c84060/docs/handoffs/oneli-iris-run-2026-12-22.md) |
| `claude/native-shell` | [7f6612e6](https://github.com/Drzet/razr2022_nuc/commit/7f6612e6842626d886f27bbd9b9e4746c4dbce49) | 0 | 33 | In main |
| `claude/notes` | [c5925c1b](https://github.com/Drzet/razr2022_nuc/commit/c5925c1b1a08d72e02c8e3cd77845ac4c11d1f10) | 0 | 425 | In main |
| `claude/oneli-camera` | [9aba1fb6](https://github.com/Drzet/razr2022_nuc/commit/9aba1fb68d21c3dc1216ba4e91eabb1a5bb4dba1) | 23 | 33 | [Ultrawide](https://github.com/Drzet/razr2022_nuc/blob/9aba1fb68d21c3dc1216ba4e91eabb1a5bb4dba1/docs/handoffs/oneli-camera.md) |
| `claude/oneli-fingerprint` | [abef9540](https://github.com/Drzet/razr2022_nuc/commit/abef9540e598c12224b77b5f377779d4b42ecd3e) | 5 | 95 | [Five-patch source](https://github.com/Drzet/razr2022_nuc/blob/abef9540e598c12224b77b5f377779d4b42ecd3e/docs/handoffs/oneli-fingerprint.md) |
| `claude/oneli-ov50a` | [64d82619](https://github.com/Drzet/razr2022_nuc/commit/64d82619251600a087520357c04870379c2a357d) | 1 | 14 | Main camera study |
| `claude/pack-telemetry` | [324c14c2](https://github.com/Drzet/razr2022_nuc/commit/324c14c2f97c459cd3883669d39f760e5fb1e030) | 14 | 1 | [P input](https://github.com/Drzet/razr2022_nuc/blob/324c14c2f97c459cd3883669d39f760e5fb1e030/docs/handoffs/oneli-flipdiag-runbook.md) |
| `claude/release-audit` | [f84ae9df](https://github.com/Drzet/razr2022_nuc/commit/f84ae9df8f2c1ff4d2db3411b1130a3cae832293) | 7 | 1 | [R offline](https://github.com/Drzet/razr2022_nuc/blob/f84ae9df8f2c1ff4d2db3411b1130a3cae832293/docs/handoffs/oneli-release-audit.md) |
| `claude/sm8475-ports-review` | [217f186b](https://github.com/Drzet/razr2022_nuc/commit/217f186b2c4cf07b84f874b5f3d690f59a6c7667) | 0 | 32 | In main |
| `claude/thermal` | [683eaece](https://github.com/Drzet/razr2022_nuc/commit/683eaece8a72a1467559638d3c4720fc0c16a172) | 3 | 1 | [T input](https://github.com/Drzet/razr2022_nuc/blob/683eaece8a72a1467559638d3c4720fc0c16a172/docs/handoffs/oneli-thermal.md) |
| `docs/oneli-hardware-status-2026-12-19` | [a1cee053](https://github.com/Drzet/razr2022_nuc/commit/a1cee053ad0984a3c65dde7823ea830eb3462973) | 1 | 293 | Preserve unique history |
| `kot/docs-oneli-wireguard-policy-routing` | [57088493](https://github.com/Drzet/razr2022_nuc/commit/570884934b63ab354832bcfd9f2c2a1461232d0c) | 0 | 94 | In main |
| `kot/oneli-wifi-docked-2026-12-20` | [b579466e](https://github.com/Drzet/razr2022_nuc/commit/b579466eda57f1ca40772feeb72598dabc44c149) | 0 | 102 | In main |
| `main` | [58493955](https://github.com/Drzet/razr2022_nuc/commit/58493955ce0952682d4f8a4f8016a7a93a568ce9) | 0 | 0 | Control |
| `sol/oneli-iris` | [c0b69acd](https://github.com/Drzet/razr2022_nuc/commit/c0b69acd676a9a539f42e1732a295a35eb37cca8) | 0 | 51 | In main |
| `sol/oneli-video-userspace` | [f6f86ebe](https://github.com/Drzet/razr2022_nuc/commit/f6f86ebe70a3b02f5bbb5ba8a57863209047a1ac) | 0 | 56 | In main |
| `sol/oneli-wifi-analysis` | [88bb9b91](https://github.com/Drzet/razr2022_nuc/commit/88bb9b91b30d5b48d099917dc4862ecec8322599) | 2 | 102 | Preserve unique history |
| `sol/oneli-wifi-kit` | [8dfc1913](https://github.com/Drzet/razr2022_nuc/commit/8dfc1913cbb9481b265624bcd60cc38159414914) | 9 | 102 | Preserve unique history |
