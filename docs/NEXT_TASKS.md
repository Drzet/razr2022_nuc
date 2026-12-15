# Userspace · Combined LED and USB indicator

Sol coordinates. **Userspace 5** owns future Userspace assignments. Userspace 4 completed the release binding before its chat stopped responding. No duplicate binding assignment is active.

The accepted offline baseline is the [release-bound Userspace handoff](https://github.com/Drzet/razr2022_nuc/blob/5c593dfaf177064a3f1cf0504336795e213e759b/docs/handoffs/2026-10-11-userspace-debian.md) and [passing fixture CI](https://github.com/Drzet/razr2022_nuc/actions/runs/49592229190). The LED kernel is `026dc9430077222e734a0edc551b72a85c892fc4`, release `7.3.0-rc6-g026dc9430077`, from [producer 16903051178](https://github.com/Drzet/razr2022_nuc/actions/runs/49582395464/artifacts/16903051178). The fixture keeps USB activation disabled. Preserve the verified USB-only image.

Userspace 5 owns private USB-enabled qualification for this exact release, including its host matcher and strict offline build checks. Boot 7 prepares and tests the packaging commands in its project chat with synthetic inputs. The owner performs the actual private build, assembly and independent saved-image verification locally. The handset trial is on hold. No handset or live USB access, flashing, or slot changes.

The sole previous queue item is archived at the [original issuing revision](https://github.com/Drzet/razr2022_nuc/blob/2fd2a9d1d34b9b381a052759ccd6f6db8b5dde37/docs/NEXT_TASKS.md), with results in the [descriptor-only handoff](https://github.com/Drzet/razr2022_nuc/blob/d48a228a71eee4b4fba7d5d5b5ef68c2ce129b72/docs/handoffs/2026-10-11-userspace-debian.md) and [observer handoff](https://github.com/Drzet/razr2022_nuc/blob/97d13bd109d23cad48e092c7b344b4c334e4c2ec/docs/handoffs/2026-10-11-userspace-debian.md).
