# The kernel as a clean branch · agreed on 26 December, for the next kernel

Today a kernel is the base plus 103 patch files, put on top at every build. `make-branch` makes the same thing as a branch `oneli/margay3`: 103 commits with their authors, dates, origins and sign-offs.

```
tools/native-shell/optional/clean-branch/make-branch COPY_OF_DRZET_LINUX
```

It needs a copy of Drzet/linux that has the base `6ae44419`. It pushes nothing. `--list` shows only patches and authors.

**Proof, 26 December, repeated by the coordinator:** base plus patches and the branch give the same tree, `b9cbacaabc7e35675035c974a84173dc1db3fab9`. 139 files differ from the base. The commit's own number changes with whoever runs it, the tree does not. All 53 sign-offs are kept, none was added.

**20 patches have no author line.** The patch files stay as they are, a recipe holds their hashes. Four were written by others as a whole, their author is set in a table in `make-branch` and the commit says so: `iris/0002` and `iris/0005` by royka1, `inner-display/0005` by Simayon, `cover-touch/0002` by Vsevolod Nevorotov. The other 16 carry the name of who added the file here, and say so.

`cover-touch/0002` was compared with the [upstream commit](https://github.com/torvalds/linux/commit/f7d9c8c1bd779dadb8ea5e6225a5ed2c301abdb2) on 27 December: every changed line is the same. A later base that contains this commit does not need our patch.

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
