#!/usr/bin/env bash
set -euo pipefail

capture_config() {
    local source=$1 target=$2
    if [[ -f $source ]]; then
        cp "$source" "$target"
        sha256sum "$target" > "$target.sha256"
    fi
}
check_hash() {
    printf '%s  %s\n' "$1" "$2" | sha256sum -c -
}
if [[ ${1:-} == --self-test ]]; then
    tmp=$(mktemp -d)
    trap 'rm -rf "$tmp"' EXIT
    printf 'CONFIG_EXAMPLE=y\n' > "$tmp/.config"
    capture_config "$tmp/.config" "$tmp/saved"
    cmp "$tmp/.config" "$tmp/saved"
    good=$(sha256sum "$tmp/saved" | cut -d' ' -f1)
    check_hash "$good" "$tmp/saved"
    if check_hash "$(printf '%064d' 0)" "$tmp/saved"; then exit 1; fi
    capture_config "$tmp/absent" "$tmp/not-created"
    test ! -e "$tmp/not-created"
    test -s "$tmp/saved.sha256"
    exit 0
fi
mode=${1:?historical or diagnostic}
case "$mode" in
    historical) snapshot=20261018T220325Z; gccver='13.3.0-6ubuntu2~24.04.1cross1'; binver=2.42-4ubuntu2.10; suffix=1 ;;
    diagnostic) snapshot=20261211T214512Z; gccver='13.3.0-6ubuntu2~24.04.2cross1'; binver=2.42-4ubuntu2.11; suffix=2 ;;
    *) exit 2 ;;
esac
root=$PWD
evidence="$root/evidence/$mode"
mkdir -p "$evidence" "$evidence/debs"
out="$root/out-$mode"
mkdir -p "$out"
finish() {
    local rc=$?
    trap - EXIT
    capture_config "$out/.config" "$evidence/last.config" || true
    printf 'exit=%s\n' "$rc" > "$evidence/exit.txt"
    exit "$rc"
}
trap finish EXIT
exec > >(tee "$evidence/preflight.log") 2>&1
printf 'snapshot=%s\ngcc=%s\nbinutils=%s\n' "$snapshot" "$gccver" "$binver" > "$evidence/identity.txt"
# Isolated official archive indices; retain signature checks, waive age only for this dated archive.
cat > "$evidence/ubuntu.sources" <<SOURCES
Types: deb
URIs: https://snapshot.ubuntu.com/ubuntu/$snapshot/
Suites: noble noble-updates noble-security
Components: main universe restricted multiverse
Architectures: amd64
Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg
Check-Valid-Until: no
SOURCES
sudo mkdir -p "$RUNNER_TEMP/oneli-lists-$mode/partial"
apt_options=(-o "Dir::Etc::sourcelist=$evidence/ubuntu.sources" -o Dir::Etc::sourceparts=- -o "Dir::State::lists=$RUNNER_TEMP/oneli-lists-$mode" -o APT::Update::Error-Mode=any)
packages=("gcc-13-aarch64-linux-gnu=$gccver" "gcc-13-aarch64-linux-gnu-base=$gccver" "cpp-13-aarch64-linux-gnu=$gccver" "gcc-13-cross-base=$gccver" "libgcc-13-dev-arm64-cross=$gccver" gcc-aarch64-linux-gnu=4:13.2.0-7ubuntu1 cpp-aarch64-linux-gnu=4:13.2.0-7ubuntu1 "binutils-aarch64-linux-gnu=$binver" pahole=1.25-0ubuntu3 dwarves=1.25-0ubuntu3)
sudo apt-get "${apt_options[@]}" update
apt-cache "${apt_options[@]}" policy "${packages[@]%%=*}" > "$evidence/apt-policy.txt"
sudo apt-get "${apt_options[@]}" -s --allow-downgrades install --no-install-recommends "${packages[@]}" make bc bison flex libssl-dev libelf-dev libncurses-dev python3 perl rsync cpio kmod zstd xz-utils file time curl > "$evidence/apt-plan.txt"
(cd "$evidence/debs"; apt-get "${apt_options[@]}" download "${packages[@]}"; sha256sum ./*.deb > ../package-sha256.txt)
# APT verifies downloaded .debs against the signed archive indices; no trusted=yes or unauthenticated override.
sudo apt-get "${apt_options[@]}" -y --allow-downgrades install --no-install-recommends "${packages[@]}" make bc bison flex libssl-dev libelf-dev libncurses-dev python3 perl rsync cpio kmod zstd xz-utils file time curl
for package in "${packages[@]}"; do
    test "$(dpkg-query -W -f='${Version}' "${package%%=*}")" = "${package#*=}"
done
dpkg-query -W > "$evidence/installed-packages.txt"
{ command -v aarch64-linux-gnu-gcc; aarch64-linux-gnu-gcc --version; aarch64-linux-gnu-ld --version; pahole --version; gcc --version; make --version; python3 --version; } > "$evidence/tools.txt"
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- RUSTUP_TOOLCHAIN=1.99.0-x86_64-unknown-linux-gnu
rustup toolchain install "$RUSTUP_TOOLCHAIN" --profile minimal
rustc -Vv | tee "$evidence/rustc.txt"
grep -Fx 'release: 1.99.0' "$evidence/rustc.txt"
grep -Fx 'LLVM version: 23.1.1' "$evidence/rustc.txt"
grep -E '^commit-hash: b940084d7[0-9a-f]{31}$' "$evidence/rustc.txt"
make -C kernel-src O="$out" defconfig
capture_config "$out/.config" "$evidence/defconfig"
(cd kernel-src; scripts/kconfig/merge_config.sh -m -O "$out" "$out/.config" arch/arm64/configs/razr-oneli-wireless.config)
capture_config "$out/.config" "$evidence/broad-merged.config"
make -C kernel-src O="$out" olddefconfig
capture_config "$out/.config" "$evidence/broad.config"
grep -E '^CONFIG_(CC_VERSION_TEXT|GCC_VERSION|AS_VERSION|LD_VERSION|RUSTC[^=]*|RUST_IS_AVAILABLE|PAHOLE_VERSION)=' "$evidence/broad.config" > "$evidence/probes.txt"
grep -Fx "CONFIG_CC_VERSION_TEXT=\"aarch64-linux-gnu-gcc (Ubuntu 13.3.0-6ubuntu2~24.04.$suffix) 13.3.0\"" "$evidence/probes.txt"
for probe in CONFIG_AS_VERSION=24200 CONFIG_LD_VERSION=24200 CONFIG_RUSTC_VERSION=109900 CONFIG_RUSTC_LLVM_VERSION=230101 CONFIG_PAHOLE_VERSION=125; do grep -Fx "$probe" "$evidence/probes.txt"; done
if [[ $mode == historical ]]; then check_hash e10f77e9c982a4c3c81c94e69922ad8ae623b71e99df88e40c415e5a6fc0b273 "$evidence/broad.config"; fi
(cd kernel-src; scripts/kconfig/merge_config.sh -m -O "$out" "$out/.config" "$root/pinned-boot/configs/oneli-reduced-platforms.config")
capture_config "$out/.config" "$evidence/reduced-merged.config"
make -C kernel-src O="$out" olddefconfig
capture_config "$out/.config" "$evidence/reduced.config"
make -C kernel-src O="$out" olddefconfig
cmp "$out/.config" "$evidence/reduced.config"
if [[ $mode == historical ]]; then
    check_hash 97ee634780847771163608e353e0086eceee6347ccd42a4d9d87d04f967981be "$evidence/reduced.config"
    python3 pinned-boot/scripts/check-oneli-reduced-config.py --accepted "$evidence/broad.config" --candidate "$evidence/reduced.config" --radio-fragment kernel-src/arch/arm64/configs/razr-oneli-wireless.config --qemu-fragment pinned-boot/configs/oneli-combined-qemu-virt.config --reductions pinned-boot/configs/oneli-reduced-platforms.config --evidence "$evidence/contract"
    make -s -C kernel-src O="$out" LOCALVERSION=-oneli-reduced1 kernelrelease | tee "$evidence/kernel.release"
    grep -Fx '7.3.0-rc6-oneli-reduced1-g7f3865ee17c3' "$evidence/kernel.release"
else
    # Distinct candidate, not an accepted diagnostic configuration; no historical check bypass.
    rc=0; diff -u "$evidence/broad.config" "$evidence/reduced.config" > "$evidence/reduction.diff" || rc=$?; test "$rc" -le 1
    for config in broad reduced; do
        previous="$root/evidence/historical/$config.config"
        if [[ -f $previous ]]; then
            rc=0; diff -u "$previous" "$evidence/$config.config" > "$evidence/historical-$config.diff" || rc=$?; test "$rc" -le 1
        fi
    done
    make -s -C kernel-src O="$out" LOCALVERSION=-oneli-usb-preflight kernelrelease | tee "$evidence/kernel.release"
    grep -F -- '-oneli-usb-preflight' "$evidence/kernel.release"
fi
printf '%s\n' "$mode CONFIG_PREFLIGHT_PASS" > "$evidence/result.txt"
