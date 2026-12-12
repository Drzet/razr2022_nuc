#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Invoked after the resident PID1's QEMU-only shutdown gate.
BB=${BB:-/bin/busybox}
ROOT=${ONELI_ROOT:-}
SELF=${ONELI_SELF:-/bin/oneli-usb-acm}
log() { printf 'RAZR_USB_ACM_%s\n' "$*"; }
fail() { log "$*"; return 1; }
hexid() {
    case "$1" in
        0x[0-9a-fA-F][0-9a-fA-F][0-9a-fA-F][0-9a-fA-F]) [ "$1" != 0x0000 ] ;;
        *) return 1 ;;
    esac
}
options() {
    enabled=0; shell_mode=0; vid=; pid=; requested=
    set -f
    for arg in $1; do
        case "$arg" in
            razr.usb_diag=1) enabled=1 ;;
            razr.usb_diag_shell=1) shell_mode=1 ;;
            razr.usb_vid=*) vid=${arg#*=} ;;
            razr.usb_pid=*) pid=${arg#*=} ;;
            razr.usb_udc=*) requested=${arg#*=} ;;
        esac
    done
    set +f
}
load_modules() {
    release=$("$BB" uname -r) || return 1
    IFS= read -r expected < "$ROOT/etc/oneli-acm.release" || return 1
    [ "$release" = "$expected" ] || return 1
    [ -r "$ROOT/etc/oneli-acm.modules" ] || return 1
    while IFS= read -r module; do
        [ -n "$module" ] || continue
        file="$ROOT/lib/modules/$release/$module"
        [ -f "$file" ] || return 1
        name=${module##*/}; name=${name%.ko}
        name=$(printf '%s' "$name" | "$BB" tr '-' '_') || return 1
        [ -d "$ROOT/sys/module/$name" ] || "$BB" insmod "$file" || return 1
    done < "$ROOT/etc/oneli-acm.modules"
}
discover() {
    tries=0
    while [ "$tries" -lt 15 ]; do
        count=0; udc=
        for node in "$ROOT"/sys/class/udc/*; do
            [ -d "$node" ] || continue
            name=${node##*/}
            [ -z "$requested" ] || [ "$name" = "$requested" ] || continue
            count=$((count + 1)); udc=$name
        done
        [ "$count" -le 1 ] || { fail UDC_AMBIGUOUS; return 1; }
        [ "$count" -ne 1 ] || return 0
        tries=$((tries + 1))
        [ "$tries" -eq 15 ] || "$BB" sleep 1
    done
    fail UDC_ABSENT
}
write_attr() {
    attr=$1; value=$2
    printf '%s\n' "$value" > "$g/$attr" || { fail "ATTR_WRITE_FAILED=$attr"; return 1; }
    IFS= read -r actual < "$g/$attr" && [ "$actual" = "$value" ] || {
        fail "ATTR_READBACK_FAILED=$attr"; return 1;
    }
}
setup() {
    hexid "$vid" && hexid "$pid" || { fail IDENTITY_REQUIRED; return 1; }
    # Kernel descriptor show functions use lower-case 0xNN/0xNNNN.
    vid=$(printf '%s' "$vid" | "$BB" tr A-F a-f) || return 1
    pid=$(printf '%s' "$pid" | "$BB" tr A-F a-f) || return 1
    load_modules || { fail MODULES_FAILED; return 1; }
    discover || return 1
    cfg="$ROOT/sys/kernel/config"
    "$BB" mkdir -p "$cfg" || return 1
    "$BB" mount -t configfs configfs "$cfg" || { fail CONFIGFS_FAILED; return 1; }
    g="$cfg/usb_gadget/oneli_diag"
    # Never take over an existing gadget or controller binding.
    "$BB" mkdir "$g" || { fail GADGET_CREATE_FAILED; return 1; }
    write_attr idVendor "$vid" || return 1
    write_attr idProduct "$pid" || return 1
    write_attr bDeviceClass 0xef || return 1
    write_attr bDeviceSubClass 0x02 || return 1
    write_attr bDeviceProtocol 0x01 || return 1
    write_attr max_speed high-speed || return 1
    # Inherit the selected producer's configfs power declarations; do not
    # modify charging or physical power policy here.

    "$BB" mkdir "$g/strings/0x409" &&
    printf '%s\n' 'Oneli Linux diagnostic' > "$g/strings/0x409/product" &&
    "$BB" mkdir "$g/configs/c.1" &&
    "$BB" mkdir "$g/functions/acm.diag" &&
    "$BB" ln -s "$g/functions/acm.diag" "$g/configs/c.1/acm.diag" || { fail GADGET_SETUP_FAILED; return 1; }
    IFS= read -r port < "$g/functions/acm.diag/port_num" || { fail PORT_FAILED; return 1; }
    case "$port" in ''|*[!0-9]*) fail PORT_FAILED; return 1 ;; esac
    tty="$ROOT/dev/ttyGS$port"
    printf '%s\n' "$udc" > "$g/UDC" || { fail BIND_FAILED; return 1; }
    IFS= read -r bound < "$g/UDC" && [ "$bound" = "$udc" ] || { fail BIND_FAILED; return 1; }
    log "BOUND=$udc tty=ttyGS$port"
}
cycle() {
    state=
    IFS= read -r state < "$ROOT/sys/class/udc/$udc/state" 2>/dev/null || :
    if [ "$state" = configured ] && [ -e "$tty" ]; then
        # Bound the tty open/write as well as the log reader. Repeat the marker
        # and buffered log for hosts opening the port late or reconnecting.
        "$BB" timeout -k 2 15 "$BB" sh "$SELF" session "$tty" || :
    fi
}
session() {
    exec 3<> "$1" || return 1
    "$BB" stty raw -echo <&3 || return 1
    printf 'RAZR_USB_ACM_READY_V1\nRAZR_USB_ACM_RELEASE=%s\n' "$("$BB" uname -r)" >&3 || return 1
    printf 'RAZR_USB_ACM_KMSG_BEGIN\n' >&3 || return 1
    # Opening /dev/kmsg starts at the oldest retained record, then follows.
    exec "$BB" cat "$ROOT/dev/kmsg" >&3
}
run() {
    options "$("$BB" cat "$ROOT/proc/cmdline")"
    [ "$enabled" = 1 ] || return 0
    [ "$shell_mode" = 0 ] || { fail SHELL_DISABLED; return 1; }
    [ -c "$ROOT/dev/kmsg" ] || { fail KMSG_DEVICE_ABSENT; return 1; }
    log KMSG_DEVICE_PRESENT
    setup || { log RESIDENT_HOLD_FALLBACK; return 1; }
    while :; do cycle; "$BB" sleep 1; done
}
case ${1-} in
    run) run ;;
    session) shift; session "$@" ;;
esac
