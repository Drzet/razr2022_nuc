# The kernel as a clean branch · agreed on 26 December, for the next kernel

Today a kernel is the base plus 103 patch files, put on top at every build. `make-branch` makes the same thing as a branch `oneli/margay3`: 103 commits with their authors, dates, origins and sign-offs.

```
tools/native-shell/optional/clean-branch/make-branch COPY_OF_DRZET_LINUX
```

It needs a copy of Drzet/linux that has the base `6ae44419`. It pushes nothing. `--list` shows only patches and authors.

**Proof, 26 December, repeated by the coordinator:** base plus patches and the branch give the same tree, `b9cbacaabc7e35675035c974a84173dc1db3fab9`. 139 files differ from the base. The commit's own number changes with whoever runs it, the tree does not. All 53 sign-offs are kept, none was added.

**20 patches have no author line.** The patch files stay as they are, a recipe holds their hashes. Four were written by others as a whole, their author is set in a table in `make-branch` and the commit says so: `iris/0002` and `iris/0005` by royka1, `inner-display/0005` by Simayon, `cover-touch/0002` by Vsevolod Nevorotov. The other 16 carry the name of who added the file here, and say so.

`cover-touch/0002` was compared with the [upstream commit](https://github.com/torvalds/linux/commit/f7d9c8c1bd779dadb8ea5e6225a5ed2c301abdb2) on 27 December: every changed line is the same. A later base that contains this commit does not need our patch.

## margay5 as a readable series · 1 January 2027, [#189](https://github.com/Drzet/razr2022_nuc/issues/189)

The start of the next kernel. `make-series` folds the 134 patches of `margay5` into 118 commits, one for one subject, with the later corrections inside. `oneli/margay3` stays as it is.

```
tools/native-shell/optional/clean-branch/make-series COPY_OF_DRZET_LINUX
```

- [Which patch went where](series-margay5.md), all 134. The order and the titles are in [`series-margay5`](series-margay5), one line for each commit.
- **Same source:** the recipe and the series both give the tree `e9734067f7b1fe86c27b2997c4a239bb9d1f8353`. The patches put one by one on real files gave it too.
- **Same numbers everywhere:** the tip is `b375c39501bfea8bb2bd30c37b9336eb9291a0f4`, whoever runs it. So a pushed branch can be compared at once.
- **How it folds:** for every line it is noted which patch brought it and which took it out. A commit is all lines of the patches so far. Nothing is merged by guess. It stops when a patch is missing or twice in the table, or when a commit would change a line that only a later one brings.
- **Each step compiles:** all 105 with code or device tree, arm64, settings of `margay5`, the whole folder of every file touched, and the phone's device tree, without a warning. Modules were not linked at each step, the bindings were not checked against their schema.

**Why not fewer:** 21 are backports or from the kernel list and stay alone, 16 of them are in Linux already and fall away at the next base. 13 are bindings, kept apart from the drivers. 29 are the device tree, by part. Work of different authors is not mixed.

**Authors:** every text, sign-off and link of a folded patch is in its commit, compared line by line. Only the flip driver has two authors: patch 122 repairs it, its author has a `Co-developed-by`. Patch 120 names Alexandru Andrieș without an address, so the commit has none. Commits 1 and 5 carry the name of who adapted them, as the patch files do. Their texts name the original. Commit 15 is our own, Linux has the same in effect.

**Not compiled by any kernel so far:** `sm8475-motorola-oneli-camera-front.dtsi`, commit 109. The phone's device tree does not include it since patch 52.

## On GitHub

[`oneli/margay3`](https://github.com/Drzet/linux/tree/oneli/margay3), pushed by the owner on 27 December, tip `252b9e4b512f`. Compared with the output of `make-branch`: authors, dates, texts and every tree are the same. It contains the base `6ae44419`. A push starts nothing there: the only workflow in the base runs for `razr/boot`.

## Building from a commit · ready for the kernel after margay5, 1 January 2027

The next kernel takes its source from one commit of the branch `oneli/margay5` ([#189](https://github.com/Drzet/razr2022_nuc/issues/189)), not from 134 patch files. Everything that `margay5` and older recipes hold stays as it is, so there are new files beside the old ones.

- [`build-commit.sh`](../../build-commit.sh) takes the place of `build-combined.sh`. It fetches the commit, stops if its tree is not that of the recipe, and then calls the same `build-lynx.sh` with the same settings.
- [`margay6/options.sh`](../margay6/options.sh) names commit and tree. Patches on top are only for work that is not in the branch yet, and the list is empty now.
- [`margay6/check-recipe`](../margay6/check-recipe): `source` checks commit, tree, settings and scripts. `tree` compares every source file in the build folder with the recipe, in place of the list of 50 drivers. `build` compares the finished image with `margay5`. Today only the name may differ.

**Before the first build:** `oneli/margay5` has to be on GitHub. `kernel` adds `build`, `run` and `phone` as for `margay5`, with the new script in `build`. The name `margay6` is a proposal.

**To prove the way once:** build it as it is. Same source, same settings, so `check-recipe build` must say PASS against `margay5`. The images will not be equal byte for byte.

**When fixes are folded in,** there is a new branch, and commit and tree change in `options.sh` and `check-recipe`. A pushed branch is never rewritten.
