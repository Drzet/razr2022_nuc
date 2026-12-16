# Userspace 5 · First native interactive ACM diagnostic · offline PASS

Advisor assignment at main 92dc48c228e3ba552aaf429c36c5f2d654e13192, rechecked unchanged. [Assignment 19 accepted result](https://github.com/Drzet/razr2022_nuc/blob/d39968c33984998e046c7c49cb71fff951ca57f7/docs/STATUS.md). Isolated branch razr/userspace-native-acm from [51e1183b](https://github.com/Drzet/razr2022_nuc/commit/51e1183bbf256dd0cb42e9ccdc7ed93d1300272c). Reference kernel c16cf8c8efab18142f931a9f703bf5281098691a, release 7.3.0-rc6-uartdiag-gc16cf8c8efab, producer17033697085 unchanged. Prior diagnostic artifact17037911594, its accepted image SHA25665cbeb320d3d74a45fdc65785fcf4ee7401dad800271ac8d6cfad1a801188439 and packaging checkout07fd214e4ca302f2c1e2057d6716c26c65d35842 preserved. No kernel build, phone operation, stock modification or image assembly.

## Retained consumer and contract

[CI49889359074](https://github.com/Drzet/razr2022_nuc/actions/runs/49889359074), job153745845949 SUCCESS. Tested source6873a8ed3a188432f2f0a279f6788e09a9c5fc61, qualifier71724726ebb5786e0dbdcad5e76d0102022ff869, workflow405f51b5d2f8536aa347f1e6b0cd9991a97749c4. [Ordinary unencrypted artifact17042305850](https://github.com/Drzet/razr2022_nuc/actions/runs/49889359074/artifacts/17042305850), ZIP411345 bytes, SHA256 e7024fa09d8052010bfd962d21e72780991b9b537871ed9dc4e72e491f2babdb; retention90 days.

| Member | Bytes where recorded | SHA256 |
|---|---:|---|
| init |708800|6f4097ee8eed8f6b8b147a987483c7262c8485c2180872f84effb55506f01786|
| contract.h | |b614f658bb2446da7fbc3f4a76d245da135159de0715ced7516852b0ca9e2f44|
| qualification-report.json | |67dd8029dbacdb1b67a203d9b081ae7d3ff0c2773fdf51ec18c01f150ee6b2ee|
| owner-binding.json | |103e8767e3cea20461eafebfb834aad170f362627593d9b973b8de9503701cd3|
| modules/libcomposite.ko |90752|665b6bf89ac5a087b2cec5abf918a429accdf490c918e6ba98116a1e6a2b3d80|
| modules/u_serial.ko |25496|c36dd490233eee01a90c25ad7b263f769b8eae3ca19b0942a3e66d756bd8a0a8|
| modules/usb_f_acm.ko |16520|1feedd12761c66a8a7af0dab2f8df16cd21a352a73b1fd8cb6a8d5519ffba724|

Prior accepted consumer ZIP, PID1, report and binding were independently downloaded and verified within new CI, same exact three modules extracted and verified. Prior producer ZIP SHA2561a5213640604018e86a851ca18a2ce5a4657320124105ace8e1e6accf9c9ad86 and its qualification evidence reused; no redundant producer build or kernel QEMU replay. New publication SHA256SUMS verified in CI before upload, decoded logs and outer ZIP API metadata checked. New ZIP bytes not independently downloaded in this chat; downstream independent verification and durable copy required.

## Implementation and reuse

Pinned Linux [gadget serial documentation](https://github.com/Drzet/linux/blob/c16cf8c8efab18142f931a9f703bf5281098691a/Documentation/usb/gadget_serial.rst), [configfs ACM ABI](https://github.com/Drzet/linux/blob/c16cf8c8efab18142f931a9f703bf5281098691a/Documentation/ABI/testing/configfs-usb-gadget-acm), [f_acm](https://github.com/Drzet/linux/blob/c16cf8c8efab18142f931a9f703bf5281098691a/drivers/usb/gadget/function/f_acm.c), [u_serial](https://github.com/Drzet/linux/blob/c16cf8c8efab18142f931a9f703bf5281098691a/drivers/usb/gadget/function/u_serial.c) and u_serial.h: configfs port_num identifies ttyGS<n>; major/minor dynamically published in sysfs; MAX_U_SERIAL_PORTS=8, close drain timeout15s. Existing successful project ACM gadget used directly, not legacy g_serial, no new driver. Reviewed mobile precedent [postmarketOS MR5000](https://gitlab.com/postmarketOS/pmaports/-/merge_requests/5000) (ACM initramfs debug shell, GPL community source); no mobile/vendor implementation copied, no vendor-specific driver needed for userspace transport. Standard Linux termios and klogctl. New GPL-2.0-only local code in userspace/n1-native-acm, generated exact derived profile from six pinned old source files, separate source manifest and generated files retained. Reference userspace/n1-indicator, capture harness and artifacts unchanged; git comparison confirms only seven added implementation/workflow/test files before handoff.

Native admission, root/selection records, exact release, configfs gadget setup, UDC topology, pinned modules and indicator driver checks reused. Same LED one-then-two milestone, 50mA/50ms, existing worker timings unchanged; 41s deadline passed to old indicator prepare. New interactive session after successful checked bind only. Same VID/PID1209:0001, same ACM descriptor layout, **distinct product ONELI_NATIVE_ACM_SESSION_V1** and descriptor marker **N1_NATIVE_ACM_DESCRIPTOR_V1**, session marker N1_NATIVE_ACM_SESSION_V1, LED marker N1_NATIVE_INDICATOR_25D4C756_V1 unchanged. Historical marker suffix not release. Old strict descriptor observer/capture harness not rebound; it cannot identify new product and is not required. Host observes fresh exact physical port and product independently.

ACM backend reads allocated port_num (0..7) and tty class dev from verified filesystem, creates exact mode0600 temporary char node on verified RAM root, opens nonblocking/no controlling tty, verifies device/inode, removes node immediately, configures raw termios. No guessed major/minor or storage mount. Fixed diagnostic vocabulary rather than arbitrary shell, chosen for read-only assignment. Existing USB/LED pseudo-filesystem writes necessary for setup/cleanup only. No networking, no external commands, no persistent storage writes, no Android/security changes. Kernel log snapshot action3 (non-consuming READ_ALL) up to32768 bytes, sanitizes terminal control bytes; raw device captures remain owner-local.

## Operator interaction (later approved physical trial only)

After fresh experimental enumeration, verify actual host ttyACM associated with same physical port and new product; use installed serial client reported by Tester, raw 8N1 no modem initialization/no flow control. No guessed /dev/ttyACM0. No automatic greeting (avoids filling gadget TX before host ready); send line `ping` and expect `PONG N1_NATIVE_ACM_SESSION_V1`. Commands terminate CR or LF; CRLF processed once. Save local transcript and kernel journal.

| Command | Expected response |
|---|---|
| help | session marker and command list |
| ping | PONG + session marker |
| uname | actual exact kernel release, or explicit error |
| identity | rechecked native board/selection and actual status/reason/site records |
| udc | checked bound controller name, driver=dwc3-qcom, OF path, live state and function |
| dmesg | BEGIN/END bounded non-consuming kernel log snapshot, or explicit unavailable |
| exit | OK exit; closing ACM and returning via ordinary reboot |

No arbitrary commands, arguments or paths. Invalid/oversize/control-containing lines rejected. Physical USB is the local owner access boundary; no authentication challenge or network listener. Log may contain device-specific information; retain locally and redact before publication.

All times from PID1 monotonic start: setup within20s (unchanged); session ends150s; cleanup cutoff177s, leaving27s including upstream 15s TTY close drain; independent parent recovery at180s. Explicit exit may accelerate recovery only after complete checked owned-gadget cleanup and no earlier than26s so indicator finishes. Parent timer independent of child I/O, including absent host, hangup, blocked output or failed cleanup; no new bind/retry on disconnect. If parent ordinary reboot returns, same one 15s delayed retry then hold. Recognized stock fallback retains41s and no interactive session; other release/unknown selection follows existing hold gate. Kernel/scheduler failures or nonreturning reboot can still prevent physical recovery; manual recovery readiness required, no claim hardware timer. No exact future return-to-stock USB duration inferred.

## Qualification and limitations

New actual shared nonblocking stream executed via PTY on x86 host, ASan/UBSan host and static ARM64 qemu-user; four groups each, identical logs SHA256df95e05f5d72c6f50ef9eefbe0ad97bb4634be7da554f858c4dc27e352433c58. Admission and actual parent wait helper fake clock tests cover hard timeout, clean early exit floor, late exit, early wake, failed/backward clock; parser checks exact vocabulary, fragmented/CRLF, invalid/oversize/control input, decimal dev numbers and sanitized logs. PTY two-way command/reply, evidence reply stubs, exit; actual sockets test silence, disconnect and backpressure. The production hardware/sysfs/log callbacks and actual USB controller not exercised, standalone PID1 not executed; static compile/inspection only for those. Two identical static builds, exact accepted compiler specs/flags, retained binary and new generated source, strict import delta (cfmakeraw, gnu_dev_makedev, klogctl, mknodat, tcgetattr, tcsetattr, unlinkat), static ELF, stack guard, no shell/process-launch symbols and marker checks PASS. Previous behavior evidence retained, not rerun. Initial CI49888976043 passed fixtures but failed static import allowlist on glibc gnu_dev_makedev (the makedev helper); fixed narrowly, and review corrected class UDC symlink resolution to exact checked controller before state/function read. No artifact from failed run. No hardware acceptance claimed for new profile.

## Boot 8 contract

Schema **oneli-native-acm-consumer-binding-v1**, report **oneli-native-acm-qualification-v1**. Actual JSON includes release/kernel/producer and ZIP digest, qualified_source_commit6873a8ed..., base_handoff51e1183b..., prior_artifact17037911594, init bytes/hash, enabled contract/report hashes, descriptor and session identities, exact modules map and policy (times and vocabulary above). All exact hashes in table. New init/contract are not compatible with old fixed binding. Preserve kernel, DTB, bootargs and all stock partners; new packaging output separate from successful diagnostic. Existing ramdisk module paths and contents unchanged; no extra executable or filesystem needed beyond the single static PID1. Accept new contract only after coordinator review, and independently verify actual downloaded ZIP/members, changed packaging inputs and saved image. No physical boot by agents. Debian rootfs16951202815 retained untouched.

**STOP: offline qualification delivered to Advisor / Boot 8.**
