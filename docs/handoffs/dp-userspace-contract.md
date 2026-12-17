# Userspace 5 · DP toolkit interface (provisional, not qualified)

Queue f0683bb665ca80787ed3927d25eec48e5e459893. Base kernel c16cf8c8efab18142f931a9f703bf5281098691a. Reuse the native shell and prior ACM admission/indicator evidence; do not alter retained artifacts. Boot owns kernel and image assembly.

## Proposed stable payload

Archive overlay rooted at ramdisk root (no leading slash in archive member names). Root-owned directories mode 0755, executable files 0755, regular evidence files 0644. No device nodes, private firmware, keys or persistent filesystem content. Toolkit files under `opt/oneli-dp/bin/`; optional library files under `opt/oneli-dp/lib/` with explicit runtime search path; licenses under `opt/oneli-dp/licenses/`. Archive manifest external to the overlay: path, bytes, SHA-256, mode and ownership. No replacement of /init or /bin/busybox by this toolkit overlay; the combined consumer must bind their exact verified versions and matching kernel/module identity separately.

Operator interface: /opt/oneli-dp/bin/dp-capture [duration seconds] starts bounded RAM-only capture independent of the ACM session; /opt/oneli-dp/bin/dp-report retrieves the saved result following reattachment. /opt/oneli-dp/bin/dp-pattern is a CPU scanout test using actual KMS connector modes; no GPU required. Data under /run/oneli-dp, no network daemon by default. A new capture must not overwrite a running capture. Preserve diagnostics on disconnect. Kernel logs may contain identifying information; owner retains raw outputs locally.

The capture must survive terminal hangup, observe disconnect/reconnect, time out within its budget, and never restart or extend PID1's independent recovery deadline. Shell loss on dock role change is not operator exit; explicit operator exit must be distinguished and the parent must reap and permit a new ACM shell. This requires a tested integration change to the existing shell supervisor, not an assumption about the imported experimental respawn patch. The combined consumer contract must record session deadlines, exact release and producer/artifact digests, actual init/BusyBox/toolkit and module hashes, size and dependency order.

Kernel needs: MSM DRM/KMS with dumb buffers, DP connector, devtmpfs, proc/sysfs, appropriate Type-C/USB and network providers. Actual Boot candidate module order and firmware dependencies remain pending. No private inputs or handset operation. No acceptance claimed until binaries and tests are retained.
