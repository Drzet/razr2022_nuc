#!/bin/bash
# Build onelifb.ko on Lynx against the kernel tree build-lynx.sh produced.
set -euo pipefail
K=${K:-$HOME/oneli/linux-ncm}
cd "$(dirname "$0")"
make -s -C $K O=out ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- M=$PWD modules
modinfo -F vermagic onelifb.ko
cp onelifb.ko ~/oneli/shell/onelifb.ko && echo "-> ~/oneli/shell/onelifb.ko"
