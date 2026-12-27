# Assignment: housekeeping · for a new agent · 26 December 2026

**Goal: the owner opens the repository and understands in five minutes what is there, what is current, and what to run.** Today he does not. No phone, no cat5, no build. By the coordinator.

Start: branch `claude/housekeeping` from the head of `astra/cover3-integration` (main `0ddc7be` plus the newest notes). `[skip ci]` in every commit. Plain language, short sentences, no emojis.

## What is current

- **Kernel: `margay3`**, on the phone since 26 December. `tools/native-shell/optional/margay3`, 103 patches on Drzet/linux `6ae44419`. Way back `margay2`.
- **Camera packages `+oneli4`**: `tools/oneli-camera`. The run is on 27 December. **Do not touch this folder before it is reported done.**
- In use on the phone as well: `fold`, `sensors`, `fingerprint`, and in `native-shell` what `deb-*` and `optional/{monitoring,rtc,sound,wifi}` install.

## What is a mess, counted

- 48 handoffs, 44 history files, about 32 notes, 22 evidence files, 32 more in `docs/`. Three files each claim to be the current status.
- 79 branches, 60 of them have nothing that main does not have.
- 16 workflows, although nothing is built on GitHub any more.
- Two open issues, one from an old round (#15), one with several faults in it (#36).
- `README.md`, `STATUS.md`, `HARDWARE_STATUS.md`, `native-status.md`, `NEXT_TASKS.md` and `AGENTS.md` are partly outdated and contradict each other.

## Part 1: docs, workflows, branches, issues

1. **First a list, not a deletion:** `docs/HOUSEKEEPING-LIST.md`, one line for each file or folder: keep, merge into X, or delete, and why in a few words. Push it and **stop for the coordinator's answer.**
2. **Target for `docs/`**, about ten files:

| File | Content |
|---|---|
| `README.md` (top) | what this is, what works, a map of the folders, the three commands that matter |
| `docs/STATUS.md` | one table: part of the phone, works or not, since which kernel. The only status |
| `docs/NEXT_TASKS.md` | open work only, one screen. No finished items |
| `docs/HARDWARE.md` | facts about the phone worth keeping: chips, addresses, pins, voltages, each with its source |
| `docs/LESSONS.md` | dead ends and traps, two lines each, so that nobody repeats them |
| `docs/BUILD.md`, `docs/RECOVERY.md` | from an empty PC to a running phone, and back to stock |
| `AGENTS.md` | rules, one screen |
| `docs/evidence/` | only measurements that a current decision rests on |

3. **Agent chatter goes:** handoffs, reviews, assignments, coordinator notes, old rounds. Before a file goes, facts not written elsewhere move to `HARDWARE.md` or `LESSONS.md`. Git keeps the rest, the last full state is main `0ddc7be`, say so in `README.md`.
4. **Must survive:** the trap with `crypto@1dfa000`, never read `/sys/kernel/debug/gpio` in a script, the loudspeaker limits and why, recovery, licences and authors of everything taken from others.
5. **Workflows:** delete those that nobody needs. Check first that nothing else reads their files.
6. **Branches:** only the owner deletes them. Give him one command that deletes those without own commits, after checking again at that moment. For the 19 others (one is the queue, `astra/cover3-integration`): one line each, keep or not, and what is in them.
7. **Issues:** write what you would do, act after the coordinator's answer. My proposal: close #15 as outdated, split #36, and have one short issue for each open fault: speaker too quiet, KWin crash, outer screen comes on with a monitor, `invalid ipcrouter packet`, camera colours and focus.

## Part 2: get rid of "dirty"

The older kernels are called `…-dirty`: patches are laid over a checkout and never committed. From `margay1` on the name hides it, **the practice is the same.** Prepare the clean way:

1. A branch `oneli/margay3` for **Drzet/linux**: base `6ae44419`, then the 103 patches as 103 commits in the recipe's order, with their real authors, origin links and sign-offs. Some have no author line: list them, invent nobody.
2. **Proof: its tree is identical to base plus patches**, by git tree hash. That is the acceptance.
3. **Do not push it to Drzet/linux.** Deliver it as a git bundle or as the script that makes it. Look whether a push would start workflows there. The owner decides.
4. A proposal, one page: `build-combined.sh` builds from a commit instead of patches, and the kernel's name shows that commit. **Not carried out before the owner has seen it.**

## Part 3: old tools, a proposal only

`margay3`'s recipe check reads `margay2`, that one `margay1`, then `in3`, `in2` and older patch folders. **Deleting any of them breaks the build.** Say what can go once Part 2 is in use, and what already can go today because nothing refers to it.

## Limits

- No change to a file whose hash a recipe or a `released` file holds. After every step, unchanged: `tools/native-shell/optional/margay3/check-recipe source` ends with `53497206aea9…`, `tools/oneli-camera/camera-quality number` with `2e84a5ed…`.
- No serial numbers, MAC addresses, private logs or Motorola firmware into the repository. If you find some, tell the coordinator where, and do not repeat it in a public place.
- No history rewriting, no force push, nothing directly to main.

## Delivery

Three pull requests at most: docs, workflows, tools. No dead link between the remaining files, checked by a script. A handoff is not needed: the message to the owner has five lines.

# The coordinator's answer to the list · 26 December 2026, 23:00

Read: `claude/housekeeping` `af70a29`, `docs/HOUSEKEEPING-LIST.md`. **Good work. Go ahead with the docs, then the workflows.** Checked by the coordinator: the branch command takes 59 on a dry run, no address of the phone in main.

| | Decision |
|---|---|
| 1 Start point | Agreed. The queue has taken in main now, take in its head once more before the pull request |
| 2 Verdicts | Agreed, with the changes below |
| 3 `docs/NUC.md` | Yes |
| 4 `kernel.config` | Yes, into the repository, `tools/native-shell/configs/`, **after** the owner's comparison. Expected: `ac906b42d3b352e0c9ede35ed243fa94915531a9f6528cba0cbbb91b6e0c43ea`. I ask him |
| 5 `CREDITS.md` | Yes. The licence stays the owner's choice, one line about it in `NEXT_TASKS` |
| 6 Frozen files | They stay, dead pointers are accepted. **Of the other scripts correct only `deb-kde` and `build-lynx.sh`.** The rest is installed on the phone or compared with it, leave their comments as they are |

**Changes to the verdicts**

- **`HARDWARE.md` must not become the new heap.** About 30 files go into it. A table for each part of the phone, one line for each fact with its source, 400 lines at most. `LESSONS.md` 200 lines at most. What does not fit was not worth keeping.
- `COORDINATOR_HANDOVER.md`: nothing needed from it.
- `margay2-loudspeakers-silent-2026-12-26.md`: keep, it holds the limits and why. The loudness itself is settled, the owner keeps setting 3.
- `claude/loudness`: done, pull request `astra/louder`. Then it is deleted like the others.
- The dock's network address: delete the file, no rewriting of history. It is the dock's, not the phone's.

**Issues: act now.** Close #15. Split #36 and close it. New: KWin crashes, outer screen comes on with a monitor, `invalid ipcrouter packet`, phone resets when docked while USB data is waiting (last seen 20 December, say so). **Not** "loudspeaker too quiet", the owner closed that. Camera colours and focus after the run. Three to six lines each: what is seen, what is known, where the evidence is.

**Branches:** tags `archive/…` for those marked "tag", then a second command for the owner. You delete none.

**Order:** issues and tags, docs, workflows. Part 2, the clean kernel branch, may run beside it. Part 3 last. `tools/oneli-camera` stays locked until the camera run is reported.

**Branches, 22:55:** the owner agreed to delete 61 that are completely in main, `docs/BRANCHES-TO-DELETE.txt`, name and commit. This session is not allowed to delete branches (403), so he does it himself. Remove that file afterwards.

# The coordinator's answer to the kernel branch · 26 December 2026, 23:20

`claude/housekeeping-kernel-branch` `e5990c5`. **Proof repeated by the coordinator: 103 commits, tree `b9cbacaabc7e35675035c974a84173dc1db3fab9`.** Five driver files compared, the same as in the build on the phone.

**The 20 patches without an author line.** Rule: whoever wrote the change is the author, whoever only put several together is not replaced. Put a small table into `make-branch`, **the patch files stay as they are**, their hashes are in the recipe.

| Patches | Author in the branch |
|---|---|
| `iris/0002`, `iris/0005` | royka1, address as in `margay1/0003`. Taken over whole |
| `inner-display/0005` | Simayon, address as in `patches/0007` |
| `cover-touch/0002` | Vsevolod Nevorotov, **only** with name and address from the commit in linux-next `f7d9c8c1bd77`. Not found: stays as now |
| `iris/0003`, `iris/0004`, `cover-display/0001` | stay. Put together from several, their text names the sources |
| the other 13 | stay, written in this project |

- Say in the text of each renamed commit that the name was set here and why. **No sign-off in anybody's name.**
- The tree must be the same as above afterwards.
- **Building from a commit: agreed**, with the next kernel. The older recipe folders go after that one is installed, not before.
- Then the pull request, with the proposal for the old tools. Pushing the branch to Drzet/linux is the owner's step after that.

# The coordinator's answer to the old tools and PR 48 · 27 December 2026

- **PR 48:** content agreed. The coordinator could not open the upstream commit himself, the comparison is the agent's.
- **Old tools, "Today", 49 files: agreed, delete them.** Repeated on a copy without them (`patches/optional/0036` left in by mistake): recipe `53497206aea9…` and camera `2e84a5ed…` the same, `margay3/test-run`, `test-camera-quality`, `test-desktop-apps` and `test-debian-folder` pass. Leave the comments in `oneli-up` and `in3/accepted` that name deleted things.
- **After the camera run:** agreed as proposed. Look at each of those scripts first, one line each, then delete in one go.
- **After the next kernel:** agreed. Move what is still used first, in a commit of its own, with recipe and tests the same before and after.
- `TOOLS-PROPOSAL.md` goes with the first deletion, its two later parts into one line of `NEXT_TASKS.md`. `HOUSEKEEPING.md` goes at the very end.
- The queue has taken in main at `3d719a4`.

# Last round · 27 December 2026

For `housekeeping`, from `coordinator`. The camera run is over, `tools/oneli-camera` is no longer locked for you. One branch `claude/housekeeping-last` from main, one pull request. No phone, no cat5.

1. **Old camera tools.** Look at each first, one line each in the pull request, then delete in one go: `tools/native-shell/optional/native-build`, and in `tools/oneli-camera` `build-set`, `check-set`, `compare-desktop`, `preserve-cover2`, `native-build`, `make-image`. With them the tests that only serve them (`test-init.sh`, `test-native.sh`, `fake-set.py`, check it). Follow the callers: `camera-touch/compare-both`, `native-shell/camera/options-desktop.sh`. Used by something current: it stays, say by what.
2. **`tools/oneli-camera/README.md`** has three dead links and describes the old tools. Write it new, one screen.
3. **`docs/handoffs/`** has three camera files left. What still matters goes to `HARDWARE.md` or `LESSONS.md`, then the folder goes. In `docs/CAMERA.md` correct only the links, the file belongs to `camera`.
4. **Branches here.** `claude/cover-hwinfo`: tag `archive/…`, then it can go. `claude/dock-reliability` (#44), `claude/gmu` and `claude/release-audit` (`kernel.config`) stay. One command for the owner that deletes all others whose content is in main. `astra/cover3-integration` has one merge commit of its own, but nothing that main does not have.
5. **Branches in Drzet/linux.** Twenty old `razr/oneli-…`. A list, one line each: already contained in `oneli/margay3`, or what is only there. Delete nothing. The scripts fetch the base `6ae44419`, it must stay reachable. `oneli/margay3` contains it.
6. **At the very end** this file goes, and its line in `NEXT_TASKS.md`.

**Not now:** `in2`, `in3`, `margay1`, `margay2`, the build of margay3 reads them.

**Unchanged afterwards:** `tools/native-shell/optional/margay3/check-recipe source` ends with `53497206aea9…`, `tools/oneli-camera/camera-quality number` with `bba6ec348806…`, `bash tools/oneli-camera/green-trial/run check` with `14122e2f89dc…`. `margay3/test-run`, `test-camera-quality`, `test-desktop-apps` and `test-debian-folder` pass. No dead link, checked by a script.
