# Proposed upstream submissions (review only)

Issue [#177](https://github.com/Drzet/razr2022_nuc/issues/177), assigned to upstream, 1 January 2027. Source only, not a build recipe.

- [IIO: ADC7 conversion timeout](adc/README.md): one independent generic patch for IIO. A review discovered the previous 10 ms deadline can reject valid long conversions; the revised patch adapts the documented 501 ms timeout and EOC check from public Qualcomm downstream prior art. Includes host fault-injection tests.
- [Device tree](dt/README.md): separate three-patch ARM/Qualcomm RFC and cover letter, no new binding for TLMM until the maintainers settle the existing thread.

Both are based on the verified current Linus tree, not the Oneli kernel. The loader rests after #192; not a dependency of the ADC change or a proposed integration. Nothing is mailed, released or prepared for a phone trial. Owner/coordinator review and separate owner-approved transmission only; do not send placeholder author identities or invent sign-offs.
