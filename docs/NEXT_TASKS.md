# Next tasks · Consolidate the working native shell

17 December 2026. [Previous queue](https://github.com/Drzet/razr2022_nuc/blob/c20ab58775351a14770bee3aeaa1a1fb0a39354c/docs/NEXT_TASKS.md) · [Source and hardware evidence](NATIVE_SHELL.md)

The owner requested immediate reconciliation. Claude has reported a working interactive root shell on the same TLMM kernel. Reuse that result. No duplicate proof-of-concept shell, fixed-command trial or kernel rebuild. Retain all existing images and distinct profiles. Keep the existing coordinator and subsystem ownership.

## Fixed reference

Kernel c16cf8c8efab18142f931a9f703bf5281098691a; release 7.3.0-rc6-uartdiag-gc16cf8c8efab; producer 17033697085. [Producer handoff](https://github.com/Drzet/razr2022_nuc/blob/3839a13bf77420234419401c4bd4dfc09090555d/docs/handoffs/2026-12-16-boot-tlmm-reservations.md). Successful diagnostic consumer 17037911594, source handoff 51e1183b; [packaging handoff](https://github.com/Drzet/razr2022_nuc/blob/34673faaf748a1b738031bbac9a7db9b309e4384/docs/handoffs/2026-12-16-boot-tlmm-packaging.md). Preserve all successful binaries, reports and image. No kernel rebuild or further TLMM experiment needed. Keep stock A and B untouched.

## Superseded intermediate milestone

The owner directs proceeding directly to a general-purpose native Linux shell rather than spending a handset trial on the fixed-command console. Preserve [qualified console 44f6fcd2](https://github.com/Drzet/razr2022_nuc/blob/44f6fcd2cd9adf95522d359eda057f31a5c40a51/docs/handoffs/2026-10-11-userspace-debian.md), artifact 17042305850 and CI 49889359074 as reusable offline evidence. Do not delete or rebuild it. Its separate final packaging is superseded; preserve any work already done.
## Userspace 5 · Close the qualification gap

Continue [existing work](https://github.com/Drzet/razr2022_nuc/tree/03dcddf972a6e9e1c97abfc30c6e281d016811d3/userspace/n1-native-shell) on razr/userspace-native-shell. Check for newer delivery first. Compare the imported USB-only reference with existing code. Reuse the proven shell, terminal and module approach where applicable. Preserve root access, release and native admission, LED and ACM checks, RAM working space, ordinary tools and a finite exit/timeout path. Keep network services and stock storage mounts out of this profile. Record the actual duration against the previous ten-minute target. Supply missing ARM64 interaction, disconnect, cleanup and timer evidence, pinned sources/licences, hashes, retained archive and consumer contract. Reuse completed tests for identical inputs. No handset access.

## Boot 8 · Close packaging only

Reuse [readiness review](https://github.com/Drzet/razr2022_nuc/blob/481fb733eaebc507cf0762f3e8f196f564f05341/docs/handoffs/2026-12-16-boot-native-shell-readiness.md). Preserve the producer and proven layout. Once the consumer contract is accepted, verify actual archive growth, placement, modules, changed inputs and independent saved-file readback. The imported packer is reference code. No new kernel or trial.

## Tester and follow-up

Assignment 20 stands. Preserve the diagnostic evidence. No duplicate first-shell trial. Tester stands by for a separately assigned session with a specific missing observation. Prioritise the reconnect and USB host/Ethernet question, then Wi-Fi MHI and display/GPU gaps in the [extended work](NATIVE_SHELL.md). All other agents remain on standby. No device operation, firmware change, slot change or new network deployment is assigned here.
