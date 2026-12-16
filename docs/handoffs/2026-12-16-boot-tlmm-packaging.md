# Final TLMM packaging handoff — PASS

Owner accepted producer, Claude placement replay and Userspace qualification. Exact tested packaging checkout 07fd214e4ca302f2c1e2057d6716c26c65d35842, scripts/package_oneli_tlmm_combined.py. CI 49882052954 job 153719995936 SUCCESS; independently reviewed actual job logs. Producer 17033697085 ZIP 31246660 bytes SHA256 1a5213640604018e86a851ca18a2ce5a4657320124105ace8e1e6accf9c9ad86. Consumer 17037911594 ZIP 386855 bytes SHA256 36380981b2cd510d59878cf42c82ef4ef17396e8a91e5f03ad4b9b1d35a3df7f. Userspace handoff 51e1183b. Release 7.3.0-rc6-uartdiag-gc16cf8c8efab. Binding aa47a8d3948527a2459bd78993c2ca471fc721b1c4f20b1db04b8ee70003b31e. Init 707224 bytes SHA256 c7fa95efa23328009d22bb9c31b9b233d0cc3d1878936d4fa5ded98076dda0fe. Contract 47c4d52a9b52e00e4dd218cd635cce56d2f2ef8182c64001e72679b5fe09d338. Report 371e41ee3469e073dd051fa10fd54407d0de543a7a842c22cf94a6634539a08b.

Actual ZIP/member checks, exact binding, static ELF and three modules, embedded DTB and linked span passed in CI. Synthetic pack/repeat/separate verify/AOSP/libarchive: 20 unchanged non-init records, four additions, six rejection controls passed. No actual handset image assembled in CI. Prior base and clock/power images untouched. No new kernel compilation, earlycon or clock/power change. Reuse accepted prior placement evidence.

## Owner-local assembly

Use actual existing absolute INPUTS, STOCK_ZIP, AOSP, PROJECT_REPO, PACK_TREE (fresh), PRIVATE_BASE paths from prior successful assembly; no guessed paths. Preserve previous images. Same ordinary local method as previous handoff 7b6e7295, with exact TLMM pins and separate output.

```bash
set -euo pipefail
umask 077
PRIVATE_RUN="$(mktemp -d "$PRIVATE_BASE/oneli-tlmm.XXXXXXXX")"
git -C "$PROJECT_REPO" fetch origin razr/boot-tlmm-reservations
git -C "$PROJECT_REPO" worktree add --detach "$PACK_TREE" 07fd214e4ca302f2c1e2057d6716c26c65d35842
gh api repos/Drzet/razr2022_nuc/actions/artifacts/17033697085/zip > "$PRIVATE_RUN/producer.zip"
printf '%s  %s\n' 1a5213640604018e86a851ca18a2ce5a4657320124105ace8e1e6accf9c9ad86 "$PRIVATE_RUN/producer.zip" | sha256sum -c -
gh api repos/Drzet/razr2022_nuc/actions/artifacts/17037911594/zip > "$PRIVATE_RUN/consumer.zip"
printf '%s  %s\n' 36380981b2cd510d59878cf42c82ef4ef17396e8a91e5f03ad4b9b1d35a3df7f "$PRIVATE_RUN/consumer.zip" | sha256sum -c -
QUAL="$PRIVATE_RUN/qualified"
mkdir -m 700 "$QUAL"
unzip -q "$PRIVATE_RUN/consumer.zip" -d "$QUAL"
(cd "$QUAL"; sha256sum -c SHA256SUMS)
chmod 600 "$QUAL/init" "$QUAL/contract.h" "$QUAL/owner-binding.json" "$QUAL/qualification-report.json"
cd "$PACK_TREE"
test "$(git rev-parse HEAD)" = 07fd214e4ca302f2c1e2057d6716c26c65d35842
git diff --quiet
git diff --cached --quiet
OUT="$PRIVATE_RUN/oneli-tlmm-indicator-combined"
APPROVED_BINDING_SHA256=aa47a8d3948527a2459bd78993c2ca471fc721b1c4f20b1db04b8ee70003b31e
for op in pack verify; do
  python3 -B scripts/package_oneli_tlmm_combined.py "$op" --inputs "$INPUTS" --stock-archive "$STOCK_ZIP" --producer "$PRIVATE_RUN/producer.zip" --init "$QUAL/init" --modules "$QUAL/modules" --aosp "$AOSP" --out "$OUT" --binding "$QUAL/owner-binding.json" --binding-sha256 "$APPROVED_BINDING_SHA256" --contract "$QUAL/contract.h" --qualification-report "$QUAL/qualification-report.json" | tee "$PRIVATE_RUN/$op.json"
done
cmp "$PRIVATE_RUN/pack.json" "$PRIVATE_RUN/verify.json"
sha256sum "$OUT/oneli-v4.PRIVATE.UNSIGNED.img"
```

Retain both ZIPs, output and reports. Both reports must PASS and match, with exact release and producer, independent unpack and record verification. Compare against prior base, not clock/power derivative. No physical boot or actual owner-local image verification claimed; owner-local inputs unavailable here. No additional build needed. STOP.
