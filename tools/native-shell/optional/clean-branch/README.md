# The kernel as a clean branch · proposal, nothing is changed yet

Today a kernel is the base plus 103 patch files, put on top at every build. `make-branch` makes the same thing as a branch `oneli/margay3`: 103 commits with their authors, dates, origins and sign-offs.

```
tools/native-shell/optional/clean-branch/make-branch COPY_OF_DRZET_LINUX
```

It needs a copy of Drzet/linux that has the base `6ae44419`. It pushes nothing. `--list` shows only patches and authors.

**Proof, 26 December, on a clean copy:** base plus patches and the branch give the same tree, `b9cbacaabc7e35675035c974a84173dc1db3fab9`. 139 files differ from the base. The commit's own number changes with whoever runs it, the tree does not. All 53 sign-offs are kept, none was added.

**20 patches have no author line.** They carry the name of who added the file here, and say so. The script lists them. `cover-touch/0002` is by Vsevolod Nevorotov, retyped, `inner-display/0005` and a part of `cover-display/0001` come from Simayon, `iris/0002` to `0005` from royka1. Astra decides whether these get other names before the branch is published.

## Pushing it to Drzet/linux

- **Nothing would start there:** the only workflow in the base runs for pushes to `razr/boot`.
- The branch contains the base, so it also protects the base from being lost.
- Owner, after Astra's release: `git push origin oneli/margay3`.

## Building from a commit

With the **next** kernel, not with `margay3`: `build-combined.sh` and `build-lynx.sh` are pinned by its recipe.

1. `build-combined.sh`: take `KCOMMIT` from the recipe if it is set, and then leave the list of default patches empty. Two lines.
2. The new recipe names the commit of the branch. New work comes as patches on top, until it is accepted. Then the branch gets these commits as well.
3. `check-recipe`: compare the tree of that commit instead of 103 files. The scripts, the settings and the start program are compared as before.
4. Prove it once: build `margay3` both ways and compare settings, device tree and list of modules. The images will not be equal byte for byte.

**Gain:** one number names the source, `git log` and `git blame` work, each author is visible, and older recipe folders are no longer needed for a build. **Cost:** one build to prove it, and the branch must never be rewritten.
