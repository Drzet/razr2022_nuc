# Next tasks · Isolated TLMM reservation diagnostic

16 December 2026. Advisor coordinates; owner relays agent assignments and local Tester reports results. [Previous queue](https://github.com/Drzet/razr2022_nuc/blob/6b758e94c2a46b2556af81c701eb6b1f88aa4987/docs/NEXT_TASKS.md). Apply WORKFLOW's streamlined diagnostic process.

## Completed comparison

Tester assignments 15–18: stock Fastboot reboot 22.382192 s; matched base 28.541813 s; clock/power variant 28.738138 s; difference +0.196325 s. Neither experimental image produced a visible LED pulse. Both returned to verified stock A, bootreason=reboot, powerup_reason empty. Argument delivery and actual kernel execution duration remain unknown. Evidence and images retained locally. No further clock/power trial needed.

## Accepted offline producer and consumer

[Boot 8 producer handoff](https://github.com/Drzet/razr2022_nuc/blob/3839a13bf77420234419401c4bd4dfc09090555d/docs/handoffs/2026-12-16-boot-tlmm-reservations.md), kernel c16cf8c8efab18142f931a9f703bf5281098691a, release 7.3.0-rc6-uartdiag-gc16cf8c8efab, producer 17033697085, CI 49864456188 SUCCESS. Only GPIO reservation property changed, matching reference hardware descriptions. [Claude placement replay](https://github.com/Drzet/razr2022_nuc/blob/a3f5531fcb4500f98ad6c0f83b24d71d5096a974/docs/notes/claude-2026-12-16-d.md) accepted for modelled placement scope. No claim of physical reset cause.

[Userspace final handoff](https://github.com/Drzet/razr2022_nuc/blob/51e1183bbf256dd0cb42e9ccdc7ed93d1300272c/docs/handoffs/2026-10-11-userspace-debian.md), CI 49878095924 SUCCESS; matching consumer 17037911594; exact binding digest aa47a8d3948527a2459bd78993c2ca471fc721b1c4f20b1db04b8ee70003b31e. Accept for offline assembly; preserve earlier artifacts. Changed-input qualification and normalized executable equivalence reported PASS.

## Accepted final packaging

[Boot 8 final packaging handoff](https://github.com/Drzet/razr2022_nuc/blob/34673faaf748a1b738031bbac9a7db9b309e4384/docs/handoffs/2026-12-16-boot-tlmm-packaging.md). Tested packer 07fd214e4ca302f2c1e2057d6716c26c65d35842; CI 49882052954 SUCCESS for actual producer and consumer binding and synthetic saved-image verification. No further compilation or qualification required. Actual local image remains to be assembled and verified.

## Tester · Assignment 19

Use the final packaging handoff and existing cat5 stock inputs to assemble and independently verify the isolated TLMM-corrected diagnostic image. Preserve earlier verified base and clock/power images. Retain the new output, reports and artifact copies in durable local storage. Compare the new image against the previous matched base, preserving boot arguments and diagnostic behavior. Subject to existing stock A and recovery readiness, conduct one owner-authorized RAM-only diagnostic trial. Reuse assignment 17's timing control if still in the same session; otherwise obtain one comparable ordinary Fastboot reboot control. Capture same-port USB events, Fastboot result, owner visual observations, return mode and available Android boot properties before any subsequent reboot. Report facts directly in Advisor chat. No flashing, slot changes, automatic retries or additional experimental changes.

Boot 8, Userspace 5, Claude and other agents: standby pending test evidence.