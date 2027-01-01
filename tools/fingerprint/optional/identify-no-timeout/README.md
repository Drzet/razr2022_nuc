# #105: source-level hour limit and parallel authentication

## Exact cause in source, not yet phone-verified

Reconstructed the installed library's source recipe: OpenDuo
7be4deca49501fa3f4c28968179b621db0d207c6 + openduo-to-oneli.patch
(bb86b49e0d334fe950a03ce6d690ea4a3510d211) + engine-enrol.patch
(ac74ae3494e710712e1141d3a4f199b1b346d11b) + kde-enrol.patch
(1b87112513f01a7082664b1f8f3c65aeb377b85d). All three applied cleanly.

**An exact 3600-second limit exists in our libfprint driver, inherited
from OpenDuo.** fingerprint/libfprint/fpc_oneli.c:27 IDENTIFY_SECONDS=3600;
worker JOB_IDENTIFY calls fpc_tee_identify(..., IDENTIFY_SECONDS, 1).
fpc_tee.c capture_rounds builds a CLOCK_MONOTONIC deadline, and
irq_wait_high polls until deadline; on no touch the caller returns
-ETIMEDOUT. result_error maps that to FP_DEVICE_ERROR_GENERAL. Therefore
fprintd sends verify-unknown-error (rather than a retry) and pam_fprintd
returns PAM_AUTHINFO_UNAVAIL. KDE sets m_unavailable, until a new greeter.
The two 60-minute failures are consistent with that exact chain
[INFERRED]; no per-event error logs, so cannot assign the 3- or 68-minute
failures. Monotonic time excludes suspended time; retries can start
a new deadline, so elapsed wall time can differ.

Sources independently inspected:
- fprintd 1.94.5 mirror
  [src/device.c](https://github.com/deepin-community/fprintd/blob/master/src/device.c),
  blob 4de4a105c640f27378b74432db09a97b16fdf28a, version from meson.build.
  verify_result_to_name, verify_cb/identify_cb only retry FP_DEVICE_RETRY;
  dev_open_cb clears failed claim and returns D-Bus Internal. VerifyStop's
  1-second cleanup timeout is not an idle timeout. No 3600-second verify
  limit found there. Exact Debian package patchset was not verified.
- [KDE 6.3.6 pamauthenticator.cpp](https://github.com/KDE/kscreenlocker/blob/v6.3.6/greeter/pamauthenticator.cpp),
  blob ef43989bca7835eb69a82e92b8548b4422c2cd58: PAM_AUTHINFO_UNAVAIL or
  PAM_MODULE_UNKNOWN permanently flags the authenticator unavailable for
  that greeter. [greeterapp.cpp](https://github.com/KDE/kscreenlocker/blob/v6.3.6/greeter/greeterapp.cpp)
  constructs separately named fingerprint/password PAM workers; DPMS off
  is a display operation. Explicit suspend/hibernate calls cancel the
  interactive authenticator; the fingerprint sensor kernel driver
  (0003-misc-fpc-tee-control.patch, 0006-misc-fpc-tee-line-level-and-count.patch)
  powers the sensor off on system suspend and back on with an open file
  on resume; it contains no one-hour timer. Screen blank is not suspend.
  No Wi-Fi power-saving call in this capture path; a platform-wide suspend
  or firmware error could interrupt it [INFERRED], not shown in logs.
  KDE release reference, not verified installed package minor.
- Secure app is opaque; the known 10-minute gatekeeper challenge expiry
  is for enrolment, not verify. No basis to claim a TA idle timeout.
- #105 on-phone evidence: zero allocation failures since 30 Dec 17:38,
  39 tidies; 28 successful/4 unsuccessful finger steps. No allocator change.

## Optional fix and selected update path

0001 is an OpenDuo post-stack patch, to be applied **after** the existing
three project patches by the explicitly selected new libfprint build.
Removes the host idle deadline for verify/identify using a named sentinel
and LONG_MAX; on ARM64 this is effectively unbounded. Existing cancellation
eventfd, bounded poll slices (60 s), touch/match/retry rules, enrolment
120-second limit and cleanup remain. No sensor resets or new polling.
Existing 2 x 10 s sudo/admin PAM timeouts still stop their requests.

0002 is a separate repo-root patch for the *screen* PAM module and
oneli-finger-login. The current timeout=604800 is one week. Simply setting
timeout=-1 with the old module is wrong: UINT_MAX selects ULONG_MAX and
the subtraction casts to a negative signed wait. Explicit bounded
60-second wait when infinite, exclude sentinel from expiry check, and
use timeout=-1 only for screen. Apply/build/install both altered script
and module together, never change global PAM. Does not change max_tries,
matching, password, PAM account or session policy. Closing/unlocking
still ends the operation via the existing fprintd cancellation path.
Unbounded idle listening may prolong existing locked-state power draw;
do not select unless owner accepts. Roll back by restoring previous
private libfprint, screen PAM module and configuration; retain the
pre-update backup (fp-update can overwrite previous .old).
The analysis delivery made no production or live change. Exact patch
application/reverse checks on reconstructed source, shell syntax check,
and compiled deadline arithmetic check; no full library/PAM build.

## Normal userspace update · #105

The coordinator approved only `0001-identify-until-cancelled.patch`.
The saved battery comparison was 89.0 mA while listening and 89.4 mA
after the reader stopped; no measurable difference in that pair.
`0002` remains unselected, the screen PAM timeout is still one week.
No change to the original build defaults or old `fp-update` commands.

After review and release, on the **unlocked** phone from the repository root,
as the normal desktop user:

```sh
tools/fingerprint/optional/identify-no-timeout/update
```

Way back, even if the build inputs or release marker are unavailable:

```sh
tools/fingerprint/optional/identify-no-timeout/update back
```

The existing Debian 13 ARM64 builder uses the same pinned upstream source,
Debian tarball hashes, and existing three OpenDuo patches followed by
`0001`. Two compilation jobs, low scheduling priority, build under the
user's cache; requires at least 1 GiB free. It asks for sudo before checking
the installed update and installs missing build dependencies together before
downloading the source. It refreshes sudo during compilation; a completed
library is retained if installation fails. The cat5 USB route is also
available (Debian 13 ARM64), one command and one to go back:

```sh
tools/fingerprint/desktop/fp-update identify
tools/fingerprint/desktop/fp-update identify-back
```

The build verifies ELF architecture and SONAME; the installer verifies the
ELF header and resolved fprintd linkage (also SONAME if readelf is present)
before stopping fprintd. It preserves the previous private library
and both hashes under root-only `/var/lib/oneli-fingerprint-lib-update`,
then atomically replaces just `/usr/local/lib/oneli-fingerprint/libfprint-2.so.2`
and starts fprintd. The loaded mapping must match the installed inode.
A failed start or mapping check restores the old library; on normal exit or
catchable interruption between stop and start, the installer tries to start
fprintd again. An interrupted update can be rolled back through the same
retained record. Repeating the update checks the recorded installed hash
before any build and verifies fprintd is running. Successful rollback
archives the record rather than overwriting it. If a reader reinstall has
replaced the library with a different hash, `back` archives the superseded
record and leaves the reinstalled library intact, so another update is possible.
The existing
`.old` copies, enrolled fingers, secure application, identity, login modules,
kernel and RPMB files stay untouched. There is no enrolment, verify or lock
test, no phone reboot; restarting fprintd cancels any current fingerprint
request, so run unlocked.

The update is not released by this PR. `update recipe` prints the hash
of the tracked build and installation inputs; a matching `released` file
is required for either update route. Rollback does not require the release.
Shell syntax and the exact tracked-input release gate checked offline; it rejected an absent release, a changed source input and an x86 build before downloads. The five review fixes were exercised in isolated temporary fixtures: missing tools installed in one simulated call, sudo before building, repeated update without build (local and cat5 routes), service restored after a simulated catchable interruption, and reinstalled library preserved while its old record is archived. These were mock commands, not a phone installation. This executor is x86_64,
without ARM64 compiler or the Debian source/build dependencies; the native
library build and actual fprintd start must be checked on the prepared ARM64
system before claiming a successful installation.

## Loading failures and concurrent password

fpc_tee_open cleans up and collapses errors to -1, including tp_open
failure. JOB_OPEN makes one attempt; fprintd's failed claim clears the
session; do_auth returns unavailable, KDE disables the worker. It *could*
retry a transient failure before reporting final failure, but needs
typed error propagation, an explicit bounded retry with cancellation,
and exclusion of permanent failures. Do not blindly retry errors in
auth or add a kernel pool: none of the retained failures is allocation
related after #111. Leave it alone pending typed evidence. Do not retry
a wrong match as if it were a transport failure.

Current sudo/admin use one sequential PAM stack: our first sufficient
pam_fprintd line blocks for as many as two 10-second attempts before
password. Linux-PAM does not run stack entries in parallel.
[ sudo 1.9.16p2 pam.c ](https://github.com/sudo-project/sudo/blob/SUDO_1_9_16p2/plugins/sudoers/auth/pam.c)
(blob 973d67bce57e35840acf162fd61aadb0d5a09d4d) sudo_pam_verify makes
one synchronous pam_authenticate; converse calls auth_getpass only
when PAM requests a password. [polkit 126 helper](https://github.com/polkit-org/polkit/blob/126/src/polkitagent/polkitagenthelper-pam.c)
(blob e415d2ec20c3708f99cd38d25a98bad18cf65b3e) similarly invokes
one PAM authentication, with single password conversation through
the helper pipe. Changing order or timeout cannot make simultaneous
input; a blocking indefinite first module would make it worse.
KDE's lock screen demonstrates correct architecture:
[pamauthenticators.cpp](https://github.com/KDE/kscreenlocker/blob/v6.3.6/greeter/pamauthenticators.cpp)
starts isolated interactive and noninteractive PAM transactions.

To achieve real simultaneous choice, separate PAM services and
frontend changes are required for sudo's terminal conversation and
polkit agent/helper respectively. Preserve identity, existing account and
session policy, attempt budgets, sudo timestamp and polkit cookie
binding; accept only a successful authorized method, cancel and join
loser, clear password buffer, release fingerprint claim, never authorize
because a request was cancelled or conversation failed. No race of
modules on one pam_handle, no password passed via shell or environment,
no bypass helper. Requires a separate reviewed userspace project, not
a kernel change; no implementation claimed. For immediate password
only, existing oneli-finger-login off sudo / off admin (separate calls)
removes the sequential fingerprint line without altering screen unlock;
not performed. Owner asked no new lock sessions.
