# SPDX-License-Identifier: GPL-2.0-only
# Sourced by build-lynx.sh. Select for the build userland, not just uname.
export ARCH=arm64
case "$(dpkg --print-architecture)" in
  arm64)
    export CROSS_COMPILE=
    SYS=/usr/lib/aarch64-linux-gnu
    DB_HOST=()
    TOOL_DEPS=(libc6-dev binutils)
    JOBS=${JOBS:-2}
    ;;
  amd64)
    export CROSS_COMPILE=aarch64-linux-gnu-
    SYS=/usr/aarch64-linux-gnu/lib
    DB_HOST=(--host=aarch64-linux-gnu)
    TOOL_DEPS=(gcc-aarch64-linux-gnu libc6-dev-arm64-cross binutils-aarch64-linux-gnu)
    JOBS=${JOBS:-$(nproc)}
    ;;
  *) echo "Need Debian/Ubuntu arm64 or amd64 userspace" >&2; exit 1 ;;
esac
[[ "$JOBS" =~ ^[1-9][0-9]*$ ]] || { echo "Invalid JOBS" >&2; exit 1; }

install_build_tools() {
  local elevate=()
  if (( EUID != 0 )); then elevate=(sudo); fi
  "${elevate[@]}" apt-get install -y -q "${TOOL_DEPS[@]}" make gcc libc6-dev lz4 bzip2 zstd kmod python3 curl git \
    bc bison flex libssl-dev libelf-dev cpio >/dev/null
}

check_build_tools() {
  local cc=${CROSS_COMPILE}gcc f
  [[ "$("$cc" -dumpmachine)" == aarch64-linux-gnu ]] || { echo "Wrong target compiler: $cc" >&2; exit 1; }
  command -v "${CROSS_COMPILE}strip" >/dev/null
  for f in "$SYS/ld-linux-aarch64.so.1" "$SYS/libc.so.6"; do
    test -r "$f" || { echo "Missing $f" >&2; exit 1; }
    LC_ALL=C readelf -h "$f" | grep 'Machine:.*AArch64' >/dev/null
  done
  echo "ARM64 build: $cc, $SYS, jobs=$JOBS"
}

check_ram_tools() {
  local f
  for f in init "$BB/busybox" dropbearmulti; do
    LC_ALL=C readelf -h "$f" | grep 'Machine:.*AArch64' >/dev/null
  done
  for f in init "$BB/busybox"; do
    if LC_ALL=C readelf -l "$f" | grep 'INTERP' >/dev/null; then
      echo "Expected static $f" >&2; exit 1
    fi
  done
  LC_ALL=C readelf -l dropbearmulti | grep -F '/lib/ld-linux-aarch64.so.1]' >/dev/null
  # The ramdisk only carries libc and the loader.
  if LC_ALL=C readelf -d dropbearmulti | grep NEEDED | grep -vF -e '[libc.so.6]' -e '[ld-linux-aarch64.so.1]' >&2; then
    echo "Unexpected Dropbear dependency" >&2; exit 1
  fi
}
