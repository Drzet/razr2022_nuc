# Userspace · First combined trial observer diagnosis · offline PASS

Sol dispatched sole offline assignment. Main pinned and rechecked `6682e7c73fa1c9a43e7cb87e7d13d491c4c00d27`, AGENTS/queue/policy read. Existing branch `razr/userspace-indicator-private-spec`; prior [combined specification handoff b1b342a](https://github.com/Drzet/razr2022_nuc/blob/b1b342aae3652e2a8cf8e3f02b9886fe3d35b87b/docs/handoffs/2026-10-11-userspace-debian.md) retained. Owner's verified combined and USB-only images unchanged. Combined enabled build [CI49619616747](https://github.com/Drzet/razr2022_nuc/actions/runs/49619616747) and saved-image identity remain coordinator-held. No handset, live USB, monitor, image, package, kernel or recovery actions. No new artifact restrictions.

## Diagnosis

Coordinator/queue report: one combined RAM-only boot loaded and returned automatically to verified stock Android A. Observer at 15378815 emitted ready, then host_read_or_event_failure with departure_observed=false. Host journal only Fastboot disconnect then stock USB enumeration; pulses unobserved. These are reported observations, not an independently inspected host journal. No positive native-path or experimental descriptor evidence.

**[INFERRED] strongest candidate: normal Fastboot device unbind teardown racing the observer's mandatory live sysfs lookup, before the USB-device remove event can be accepted.** Old observer reopens the canonical device and reads devpath, idVendor, idProduct, busnum, devnum, speed and inode for add/bind/unbind/change. FileNotFoundError at resolve/read/stat or ValueError converting an attribute goes to the same generic failure and exits without departure. An inventory read/race on an earlier USB-device event, select/recvmsg OSError (including ENOBUFS) or sequence read/parse failure can also explain the result. parse_event's own malformed packet exceptions instead become fixed event_format, not the generic failure. A failure after accepting remove would normally report departure_observed=true, so that is a weaker explanation.

Source support in pinned project Linux 026dc9430077222e734a0edc551b72a85c892fc4, GPL-2.0 source; not the exact cat5 host kernel:
- [usb_disconnect](https://github.com/Drzet/linux/blob/026dc9430077222e734a0edc551b72a85c892fc4/drivers/usb/core/hub.c#L2325) disables device then calls device_del.
- [device_del](https://github.com/Drzet/linux/blob/026dc9430077222e734a0edc551b72a85c892fc4/drivers/base/core.c#L3919) removes attributes before bus_remove_device and emits KOBJ_REMOVE later.
- [bus_remove_device](https://github.com/Drzet/linux/blob/026dc9430077222e734a0edc551b72a85c892fc4/drivers/base/bus.c#L640) removes bus symlink/groups before releasing driver.
- [driver release](https://github.com/Drzet/linux/blob/026dc9430077222e734a0edc551b72a85c892fc4/drivers/base/dd.c#L1318) emits KOBJ_UNBIND at the end.
- [USB device sysfs groups](https://github.com/Drzet/linux/blob/026dc9430077222e734a0edc551b72a85c892fc4/drivers/usb/core/sysfs.c#L789) include every attribute reread above.

Thus the old observer can encounter missing attrs even on ordinary teardown, and may fail before consuming remove. The original exact operation, errno and host event ordering were discarded; no confirmed root cause. Suppressing CDC ACM does not prevent ordinary USB device unbind. **The strict teardown race remains possible in this diagnostic revision.** No retry, skip, cached-generation acceptance or relaxed reconciliation introduced. If Sol wants a robust unbind/remove transition rather than diagnosis, review a separate strict contiguous-event/generation reconciliation design before implementing; a blind repeated trial may just reproduce the host failure.

## Runnable changes

[Tested source 9e3dbade5b4ac9f0b808318af334ba720cfa045d](https://github.com/Drzet/razr2022_nuc/commit/9e3dbade5b4ac9f0b808318af334ba720cfa045d). [Observer](https://github.com/Drzet/razr2022_nuc/blob/9e3dbade5b4ac9f0b808318af334ba720cfa045d/tools/oneli-indicator-private-observer.py) SHA256 `4e35a33c51f7132fd614d9143d0c60cf6661d7ddb387f379726af20d442ca1ba`; [tests](https://github.com/Drzet/razr2022_nuc/blob/9e3dbade5b4ac9f0b808318af334ba720cfa045d/tests/userspace/indicator-private-observer-test.py) SHA256 `4e1a81d14d4a331344c6290532a816f433132da38bc6f111a44c451f4a2dcbe8`. Independently hashed exact connector source. Compare against b1b342a: only these two files changed. JS matcher unchanged SHA256 `e791eac2c4b9a8ffc8225051eca26dfc531a34a8c3bed3b5a66fb7ebb3ab6318`. Prior GPL-2.0-only observer reused, no new driver/transport mechanism. Same release, product, shared ID, strict collision/readback, credential, generation and sequence gates, device code and pulse/parent timing unchanged.

Existing fixed failure reason preserved; caught host exceptions now carry fixed phase/operation/category, bounded numeric errno or null, standard errno name or null, and whitelisted USB action or null. Granular operations include netlink setup/wait/receive, sequence read/parse, sysfs resolve/individual attrs/parse/stat, inventory/interface listing/resolution, isolation checks, usbfs open/stat/control/close and preflight read/JSON. No raw exception message, path, serial, topology, packet or descriptor logged. Negative USB ioctl retains descriptor_transfer with errno. Secondary close error does not replace an already recorded primary failure. Failure still invalidates positive and stock-candidate evidence; no fail-open. Example **synthetic** result excerpt:
```json
{"reason":"host_read_or_event_failure","departure_observed":false,"native_positive":false,"stock_usb_candidate":false,"host_failure":{"phase":"event_device","operation":"sysfs_read_devpath","category":"os_error","errno":2,"errno_name":"ENOENT","usb_action":"unbind"}}
```
No actual trial cause established by this example.

## Host-only offline check and operator cue

On exact tested checkout, with Python3 and Node available:
```sh
python3 tools/oneli-indicator-private-observer.py --check-offline
python3 tools/oneli-indicator-private-observer.py --check-offline --preflight /private/path/approved-observer.json
python3 tests/userspace/indicator-private-observer-test.py
```
Second command optional, uses actual private preflight path (placeholder above). First two check Linux 64-bit supported ABI and optional preflight schema/attestations, return offline_check=PASS, ready=false, live_usb_checked=false, netlink_checked=false. No socket, sysfs or usbfs access. Third runs only synthetic backend and mocked I/O reproductions. These do not validate real host permissions, topology, kernel event ordering or device accessibility. No host-side check run on cat5 here.

Future coordinator-approved observation only: existing --observe --preflight invocation now first prints an explicit stderr prompt to position eyes on handset LED and type exact READY when watching and able to signal coordinator. Missing/incorrect acknowledgement aborts before backend construction. On successful baseline/inventory the observer emits flushed JSON ready:true with launch_cue=WATCH HANDSET NOW; coordinator may dispatch only the reviewed single trial. No dispatch before BOTH human acknowledgement and observer ready; if no ready, stop. Pre-ack waiting is outside transfer budget; actual dispatch still controlled by independent operator timer. Owner observes the single native group then two bind/readback pulses, if present; no third group. Do not automate the human acknowledgement. No new handset trial authorized here.

## Evidence

[CI49628820333](https://github.com/Drzet/razr2022_nuc/actions/runs/49628820333), job152843933232 SUCCESS; [text artifact16920064303](https://github.com/Drzet/razr2022_nuc/actions/runs/49628820333/artifacts/16920064303), API-reported digest sha256:d400689b5dcc258f888f339f411749fc941c9e3db67e7dca8f716c9d1de79891, size3320 bytes. Independently inspected decoded logs and run status; artifact bytes not independently downloaded/rehashed. Interim observer-only CI49628702943 also SUCCESS. Existing workflow unchanged.

21 unittest groups PASS (previous13 +8). Targeted actual device() with mocked Path I/O reproduces unbind missing canonical path, devpath, busnum, inode; malformed busnum; disappearing inventory link after remove (departure true distinguishes); select EINTR, receive ENOBUFS, invalid sequence integer; primary/cleanup failures; no USB/netlink in offline check; wrong/EOF acknowledgment blocks observation, explicit ready cue. These reproduce the failure class and sanitized operation, not the actual host event. Existing matching, credential, collision and release isolation tests still pass; 467 JS assertions and 400 differential cases pass; 276+276 synthetic gates and exact six bound source pins pass in unchanged scoped workflow. No private enabled executable or image rebuilt.

**STOP.** Return to Sol for review. Observer diagnostic revision is offline qualified, not a proven fix for teardown ordering. Actual host cause and native execution/LED/USB evidence remain unconfirmed. No second trial initiated.
