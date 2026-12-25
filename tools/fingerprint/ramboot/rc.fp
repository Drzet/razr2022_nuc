#!/bin/sh
# Replaces /etc/rc.local in the fingerprint RAM image only. $1 = ncm | acm | none.
# An empty tmpfs on /debian: oneli-up then never mounts the installed Debian, so
# nothing on userdata is read or written and the handoff to it cannot happen.
mkdir -p /debian; mount -t tmpfs -o size=1m,mode=0755 none /debian
grep -q '^none /debian tmpfs' /proc/mounts || { echo "fp-test: STOP, no tmpfs on /debian" > /dev/kmsg; exec /bin/sh -c 'sleep 10; reboot -f'; }
{ /bin/fp-run; echo "R ended $?"; } > /run/fp.log 2>&1 &
# Back to the installed system by itself after 15 minutes. "touch /run/stay" cancels.
( sleep 900; [ -e /run/stay ] || reboot ) > /dev/null 2>&1 &
exec /bin/sh /etc/rc.local.base "$@"
