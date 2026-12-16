# Boot 7 · UART producer PASS; standard earlycon request prepared; consumer binding open

16 December 2026. Main 71137374efadbb00995dedddbf5c341ca5cb1b36 pinned and rechecked identical. AGENTS/NEXT_TASKS read. Owner/Advisor follow-up asks review of earlycon omission and final release coordination. [Previous UART checkpoint77c0bb16](https://github.com/Drzet/razr2022_nuc/blob/77c0bb1648e93f389fe8cadec2b5a6472072e10e/docs/handoffs/2026-10-12-boot-seventh-console-v2-repackage.md). No new kernel build, DT/driver change, firmware or security-policy change, private input access, handset or USB operation.

## Actual completed producer

[Run49692178480](https://github.com/Drzet/razr2022_nuc/actions/runs/49692178480), job153068451685 SUCCESS, independently checked actual logs. Source839fbb81db1098250bc4d43c22cd103a0c754487; project1ada9395a587d4387b66d906ea42e34c6bf9a45f; release7.3.0-rc6-uartdiag-g839fbb81db10 (33-byte LF file). Actual config delta only CONSOLE_LOGLEVEL_DEFAULT=8 and LOCALVERSION="-uartdiag"; PRINTK_TIME was already y. Native DTB byte-identical. GENI core/serial/console/earlycon all built in, linked exact symbols and PREL32 initcall verified. Prior recovery ABI and module vermagic checks PASS; actual QEMU PL011 early/normal console, timestamps, fallback PID1 and shutdown PASS, not GENI hardware. [Producer16952163525](https://github.com/Drzet/razr2022_nuc/actions/runs/49692178480/artifacts/16952163525) ZIP80578955 SHA256 c83b92582df06388e6c417d2da4a2b3aa06799d0eeefbca951ce38502cf6005a. [Verification16953506059](https://github.com/Drzet/razr2022_nuc/actions/runs/49692178480/artifacts/16953506059) ZIP80799 SHA25600cecec8530889570315854fc1cdb821d510619ded9525f1ac74a65cde8ee40e. Logs/API checked, actual ZIP bytes not downloaded in this chat. Existing producer is the final kernel identity for the standard header-only earlycon configuration. Manifest pins from actual CI:
```
85960154b0ae31c9296f3b596928627a31df51806496b7806d0e77bd61b02a66  Image
9c854ab9045259cd903d5513f6b14dd1d25f5ddd2703d55ef38839c1d0122c12  Module.symvers
4869ca2fbc5357b1455377e9226dfec8eba7ba2f1022a222c93451f3e3489cb4  System.map
f53a66c9e099f74f0286ad875a15fc0863803fe75d0f6a4a3c3a8c5986098710  kernel.config
25d6f93afc7152d0ef4c2124a7f8529157b9a067d3f22521b24507671044f739  kernel.release
7a15a412170240d3f851daf7be26eb210bb1ab67f8addad97235127c059a8fc1  modules.builtin
c6f60de3adb57e7b5159e3d12c43e8128da3ff42848166ff3ca102b4bd604fd8  modules.builtin.modinfo
4bd4a6759716d107cf69eaacd1d7307278c6b13cec5ca57835b663475e660ddf  modules.order
fc781c3ccd441d20ec9df7fad1eca9f4445a2c32b383fa58e5e094c704978453  modules.tar.zst
ddc12edfc689fff0f4296544ec2aa2f95fe995f3491b8c432edbc34ad94257c0  sm8475-motorola-oneli.dtb
865f1ee5efac4b0a371ebce5784d367b313dc438d3c53e06e5b1c3b87e64d072  source-identity.txt
```
Image37095936, config260379, DTB108891 bytes. CI module digests libcomposite.ko b2a85c1a7319988b049a515942ed6f2435dd0f934634b1bdcb2b507576d1d47b; u_serial.ko c1d2347d748eeebd2cca31ecba760540b639cc73505703b8eb86aa8422e300da; usb_f_acm.ko b007a7f25a345a238cb0e631c6a5e95a6813b5ca1183c2c8dd5e7f00244bff16. Actual module sizes/dependency closure to verify on extracted archive, not inferred. Exact vermagic release + SMP preempt mod_unload aarch64 verified in CI.

## Earlycon review and preparation

Earlier build deliberately left command-line activation unchanged pending hardware verification. The absence of the argument was a diagnostic limitation, not absent driver support. Native DT already selects UART7 serial0 /soc@0/geniqup@9c0000/serial@99c000, qcom,geni-debug-uart, stdout-path serial0:115200n8 and normal ttyMSM0 console. Pinned driver declares OF_EARLYCON_DECLARE(qcom_geni,"qcom,geni-debug-uart",...), with early setup requiring existing GENI UART initialization. Standard bare earlycon parameter uses selected tree stdout-path; can also use firmware-provided stdout on fallback, so not proof of native selection. Earlycon runs after initial boot/PI stages, not firmware tracing or earliest CPU entry. Do not force early MMIO/firmware debug access. Physical routing, electrical conditions, firmware initialization and ability to receive ordinary kernel console remain owner verification items.

Claude proposed CMDLINE_FORCE; rejected because arch/arm64/Kconfig ARM64_ONELI_FDT_TEST depends on !CMDLINE_FORCE && !CMDLINE_EXTEND && !BOOT_CONFIG. CONFIG_CMDLINE alone is only a fallback default when loader args absent. Preserve all existing runtime args and policy. Chosen method: optional standard bare earlycon appended to the approved ordinary unsigned boot image's existing header cmdline, preserving exact all other bytes. This relies on ordinary loader forwarding of header args; loader may decline/omit them. No claim of actual earlycon activation or fallback UART availability. If not forwarded, report limitation rather than alter debug/security policy or override loader. No explicit physical MMIO override, no additional console shell or kernel changes. Existing normal image remains intact.

[Header-only tool](https://github.com/Drzet/razr2022_nuc/blob/78f9b3d2ba91c26a57c9980d8390d65a04d11df4/scripts/oneli_uart_earlycon.py), tested commit78f9b3d2ba91c26a57c9980d8390d65a04d11df4; [CI49792044740](https://github.com/Drzet/razr2022_nuc/actions/runs/49792044740) job153401845847 SUCCESS, log checked three valid synthetic additions,11 rejection controls. Existing v4 layout parser, exact Image digest/length/release, approved whole base image hash, unsigned canonical header/section/padding, rejects conflicting or complex cmdline, no overwrite, saved comparison ensures only header cmdline field changed; no actual private image input. No kernel build. Actual base assembly and independent verification must precede optional header-only derivative. Use only after coordinator approval of matched consumer and verified base. Owner-local variables are actual paths and independently approved saved base hash; no inferred paths. Fresh private output directory and distinct filename. Offline commands:
```bash
python3 -B scripts/oneli_uart_earlycon.py prepare --base "$VERIFIED_BASE_IMAGE" --base-sha256 "$APPROVED_BASE_SHA256" --out "$EARLYCON_IMAGE"
python3 -B scripts/oneli_uart_earlycon.py verify --base "$VERIFIED_BASE_IMAGE" --base-sha256 "$APPROVED_BASE_SHA256" --out "$EARLYCON_IMAGE"
sha256sum "$EARLYCON_IMAGE"
```
Both PASS_HEADER_ONLY with matching image hash, release and unchanged ramdisk/kernel digest. Preserve base pack/verify report and derivative report separately; do not misrepresent derivative as original packer's saved image or reuse its capture approval. Final derivative SHA and applicable recovery/readiness approval separately required. Do not invoke any handset command from this handoff.

## Userspace 5 coordination and remaining packaging dependency

[Issue #13 coordination response](https://github.com/Drzet/razr2022_nuc/issues/13#issuecomment-7769971218) posted to Userspace 5/Advisor, final actual release/producer/config/DT/verification/module digests; explicitly no new kernel compilation for earlycon. Requested one matching ordinary qualified ELF/report/modules, actual sizes/dependency closure, binding schema and marker with existing experiment identity/harness retained. User/Advisor relays assignments, no other chat dispatch. Userspace acknowledgment not yet observed. Rebind prior combined pack/verify only once actual reviewed consumer contract available; preserve previous images/wrappers. Do not treat the header-only tool as full UART combined packer or a substitute for release-matched base image verification. Final base packer rebind, approved consumer identity, actual assembly/verification and physical UART readiness remain open. No hardware action or automatic retries.

**STOP:** UART producer accepted build/verification complete; standard earlycon optional header configuration synthetic PASS, final consumer coordination published. No further build needed for this method.
