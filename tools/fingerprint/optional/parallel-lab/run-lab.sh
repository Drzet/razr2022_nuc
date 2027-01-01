#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
# No sudo, system PAM edits, packages, devices, or system bus. Existing extracted Debian root only.
set -eu
[ "$(id -u)" -ne 0 ] || { echo 'Do not run privileged'; exit 2; }
[ "$#" -eq 1 ] || { echo 'usage: sh run-lab.sh /absolute/path/to/extracted-debian-root'; exit 2; }
root=$(realpath "$1")
[ "$root" != / ] || { echo 'Use a disposable extracted root'; exit 2; }
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
case "$root" in *' '*) echo 'Use a path without spaces'; exit 2;; esac
# The host-architecture extracted root must contain exactly the dependencies named in README.
arch=$(dpkg-architecture -qDEB_HOST_MULTIARCH)
lib=$root/usr/lib/$arch
build=$(mktemp -d)
trap 'rm -rf -- "$build"' EXIT HUP INT TERM
export PYTHONDONTWRITEBYTECODE=1
(cd "$here" && python3 -m unittest -v test_supervisor)
cc -Wall -Wextra -Werror -I "$root/usr/include" "$here/pam-lab.c" -L "$lib" -Wl,-rpath,"$lib" -lpam -o "$build/pam-lab"
cc -Wall -Wextra -Werror -fPIC -shared -I "$root/usr/include" "$here/pam-fixture.c" -L "$lib" -lpam -o "$build/pam-fixture.so"
mkdir -m 700 "$build/conf"
: > "$build/conf/.oneli-private-lab"
printf 'auth required %s/pam-fixture.so\naccount required %s/pam-fixture.so\n' "$build" "$build" > "$build/conf/password"
printf 'auth required %s/security/pam_fprintd.so timeout=-1 max-tries=-1\naccount required %s/security/pam_permit.so\n' "$lib" "$lib" > "$build/conf/finger"
status=0
if printf 'fixture-not-a-real-password\n' | "$build/pam-lab" password "$build/conf"; then
  echo 'Private PAM synthetic correct-password PASS'
else
  echo 'Private PAM correct-password FAIL (see PAM return above)'; status=1
fi
if printf 'wrong-fixture\n' | "$build/pam-lab" password "$build/conf"; then
  echo 'Private PAM wrong-password FAIL'; status=1
else
  echo 'Private PAM wrong password not accepted; not a full pass unless positive control passed'
fi
export LAB_BUILD_DIR=$build LAB_SYSROOT=$root
export PYTHONPATH=$here:$root/usr/lib/python3/dist-packages
export GI_TYPELIB_PATH=$lib/girepository-1.0 LD_LIBRARY_PATH=$lib
if /usr/bin/python3 -u "$here/virtual_test.py"; then :; else status=1; fi
exit "$status"
