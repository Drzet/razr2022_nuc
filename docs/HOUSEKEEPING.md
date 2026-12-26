# Assignment: housekeeping · for a new agent · 26 December 2026

**Goal: the owner opens the repository and understands in five minutes what is there, what is current, and what to run.** Today he does not. No phone, no cat5, no build. By Astra, the coordinator.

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

1. **First a list, not a deletion:** `docs/HOUSEKEEPING-LIST.md`, one line for each file or folder: keep, merge into X, or delete, and why in a few words. Push it and **stop for Astra's answer.**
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
7. **Issues:** write what you would do, act after Astra's answer. My proposal: close #15 as outdated, split #36, and have one short issue for each open fault: speaker too quiet, KWin crash, outer screen comes on with a monitor, `invalid ipcrouter packet`, camera colours and focus.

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
- No serial numbers, MAC addresses, private logs or Motorola firmware into the repository. If you find some, tell Astra where, and do not repeat it in a public place.
- No history rewriting, no force push, nothing directly to main.

## Delivery

Three pull requests at most: docs, workflows, tools. No dead link between the remaining files, checked by a script. A handoff is not needed: the message to the owner has five lines.
