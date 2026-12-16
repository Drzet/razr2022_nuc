# Next tasks · Isolated TLMM reservation diagnostic

16 December 2026. Advisor coordinates; owner relays agent assignments and local Tester reports results. [Previous queue](https://github.com/Drzet/razr2022_nuc/blob/6b758e94c2a46b2556af81c701eb6b1f88aa4987/docs/NEXT_TASKS.md). Apply WORKFLOW's streamlined diagnostic process.

## Completed comparison

Tester assignments 15–18: stock Fastboot reboot 22.382192 s; matched base 28.541813 s; clock/power variant 28.738138 s; difference +0.196325 s. Neither experimental image produced a visible LED pulse. Both returned to verified stock A, bootreason=reboot, powerup_reason empty. Argument delivery and actual kernel execution duration remain unknown. Evidence and images retained locally. No further clock/power trial needed.

## Accepted offline producer and consumer

[Boot 8 producer handoff](https://github.com/Drzet/razr2022_nuc/blob/3839a13bf77420234419401c4bd4dfc09090555d/docs/handoffs/2026-12-16-boot-tlmm-reservations.md), kernel c16cf8c8efab18142f931a9f703bf5281098691a, release 7.3.0-rc6-uartdiag-gc16cf8c8efab, producer 17033697085, CI 49864456188 SUCCESS. Only GPIO reservation property changed, matching reference hardware descriptions. [Claude placement replay](https://github.com/Drzet/razr2022_nuc/blob/a3f5531fcb4500f98ad6c0f83b24d71d5096a974/docs/notes/claude-2026-12-16-d.md) accepted for modelled placement scope. No claim of physical reset cause.

[Userspace final handoff](https://github.com/Drzet/razr2022_nuc/blob/51e1183bbf256dd0cb42e9ccdc7ed93d1300272c/docs/handoffs/2026-10-11-userspace-debian.md), CI 49878095924 SUCCESS; matching consumer 17037911594; exact binding digest aa47a8d3948527a2459bd78993c2ca471fc721b1c4f20b1db04b8ee70003b31e. Accept for offline assembly; preserve earlier artifacts. Changed-input qualification and normalized executable equivalence reported PASS.

## Boot 8 · Finish packaging binding

Packaging checkpoint 12b3f6e99f2c4864a0f4d60a1a1b830ea06ebd55, CI 49877628464 SUCCESS for producer verification only. Consumer gate explicitly closed. Finish matching consumer binding using the accepted Userspace handoff and existing packer, verify changed inputs and saved-image packaging procedure. No new kernel or consumer build, no unrelated changes. Publish final handoff and stop.

## Tester · Standby

Await final packaging handoff. Preserve existing durable evidence. No additional handset operation until assigned the completed diagnostic. Compare isolated board-description correction against the matched base. No unrelated changes, partition writes or slot changes.

Userspace 5 and Claude: completed, standby. Other agents standby.
