# Rules for agents

The owner relays messages, builds, tests on the phone, merges and deletes branches. `coordinator` may merge what it has reviewed, and its own queue changes, but asks before a merge that releases something for the phone or cat5 (owner, 28 December). Read [NEXT_TASKS](docs/NEXT_TASKS.md) and [LESSONS](docs/LESSONS.md) first. A task starts only when the owner relays it.

## Who is who

**Every agent has one ID, named after its job.** Model names and first names are no IDs: two agents here are called Astra, most are Claude.

| ID | Job | Chat | Runs on | Older records say |
|---|---|---|---|---|
| `coordinator` | queue, reviews, releases, joining branches | `oneli-coordinator` | Claude | Astra |
| `kernel` | drivers, device tree, display, Wi-Fi, storage | `oneli-kernel` | Claude | kernel agent, camera agent |
| `camera` | rear cameras, libcamera, automatic brightness | `oneli-camera` | OpenAI, Astra 6.3 | nothing, new since 27 December |
| `sound` | loudspeaker, microphones, DisplayPort sound | `oneli-sound` | Claude | audio agent |
| `housekeeping` | docs, issues, old files, clean kernel branch | `oneli-housekeeping` | Claude | housekeeping agent |
| `flip` | flip battery and its charger | `oneli-flip` | not recorded | nothing, new since 27 December |
| `cellular` | modem, eSIM, mobile data | `oneli-cellular` | Claude | nothing, new since 29 December |
| `on-phone` | runs commands on the phone itself, guides the owner there | `oneli-on-phone` | Claude | local agent |
| `power` | leads the work on standby ([#136](https://github.com/Drzet/razr2022_nuc/issues/136)), first review of its two agents | not recorded | not recorded | nothing, new since 31 December |
| `power-collapse` | what keeps the chip from deep sleep, offline ([#137](https://github.com/Drzet/razr2022_nuc/issues/137)) | not recorded | OpenAI, Astra 6.3 | nothing, new since 31 December |
| `power-suspend` | sleep counters, suspend and resume, measuring tools, offline ([#139](https://github.com/Drzet/razr2022_nuc/issues/139)) | not recorded | Claude | nothing, new since 31 December |
| `upstream` | getting the phone into the normal Linux kernel, offline ([#177](https://github.com/Drzet/razr2022_nuc/issues/177)) | not recorded | OpenAI | Kot, Dot |

- **Until 25 December the coordinator was another agent, also called Astra.** What she decided still holds. "Astra" in any older record, commit, pull request or branch name means the coordinator of that day, never `camera`.
- **Messages** start with sender and receiver: `coordinator → camera: …`
- **Branches:** `ID/topic`, for example `camera/checkerboard`. If an agent may only push `claude/…`: `claude/ID-topic`. Existing branches keep their names until they are merged.
- **Commits:** the subject starts with the ID, `camera: …`. The author field does not tell agents apart.
- **In files** write the ID, not "I", "my" or a first name.
- A new agent gets its ID here first, from the coordinator. An ID is not given to a second agent.

## Who does what

**The agent owns its task from cause to finish:** code, tests, commands for the owner, reading his output, the record, its own line in NEXT_TASKS. The owner talks to that agent directly, errors go there too.

**`coordinator` only:** order of the work, who gets it, conflicts between tasks, release of the risky steps below. It writes no code, repairs nothing in a delivery, repeats no tests and gives no commands for another agent's task. A fault goes back in one line.

| Step | Who releases |
|---|---|
| Has a tested way back and touches neither kernel, partitions, power, charging nor sound level: packages, desktop, settings, camera tuning | **the agent itself**, also the line in a `released` file |
| Kernel, `boot_a`, partitions, power, charging, heat, sound level, the camera stabiliser | `coordinator`, after reading the change |
| Files another agent works on, or a new direction | ask `coordinator` first |

**Before a delivery** the agent runs the whole route it asks the owner to run, as far as it goes without phone and cat5. **The pull request says in ten lines at most:** what changes, what was tested and how it ended, what was not, the way back. `coordinator` reads that and the risky lines, not everything.

**Pull requests go to main,** one for each finished task, not through the coordinator's branch. Only `power-collapse` and `power-suspend` deliver to `power/margay5` ([#136](https://github.com/Drzet/razr2022_nuc/issues/136)). `power` releases nothing for the phone, the table above holds. Repository, branches, backups: `housekeeping`.

**Never**
- Read `/sys/kernel/debug/gpio` in a script. It resets the phone.
- Write the bootloader chain, the phone's own partitions or the table of `sde`. The list is in [RECOVERY](docs/RECOVERY.md).
- Push to main, force a push, rewrite history, delete a branch.
- Put Motorola's firmware, serial numbers, network addresses, keys or private logs into the repository. If you find some, tell the coordinator where, not in public.
- Change a file whose hash a recipe or a `released-…` file holds.

**Kernel work**
- **No patches on top of our own patches** (agreed on 26 December, not kept in `margay4` and `margay5`). The kernel after `margay5` is built from a commit of the branch `oneli/margay5` ([#189](https://github.com/Drzet/razr2022_nuc/issues/189)). New work is one patch for one subject on top of that branch, in a recipe under `tools/native-shell/optional`.
  - A mistake in a patch that no released kernel holds yet: correct that patch. Do not add a second one.
  - A mistake in something already released: one patch that says which commit it repairs. Before the next kernel `housekeeping` folds it into that commit, on a new branch. A pushed branch is never rewritten.
  - Until the branch is there, patch files on `6ae44419` as before. Files of released recipes stay as they are.
- Device tree files that others share only when the task names them, as their own patch.
- Look first: upstream, lists, [sister phones](docs/HARDWARE.md#sister-phones-to-look-at), Motorola's source. Keep author, origin and licence of what you take, and add it to [CREDITS](CREDITS.md). No licence means: read only.
- Pick one cause at a time and compare with an unchanged kernel.

**Work**
- One branch for each task. `[skip ci]` in every commit. No builds on GitHub.
- Kernels and flashing: owner only, after the coordinator's release. Compiling single files as a check is fine.
- Every script for the owner has a check, a way back, and stops with one clear sentence.
- Say what was seen on the phone, what was only computed, and what you guess: `[INFERRED]`.
- Do not test again what is recorded. No repeat runs, no extra restarts.

**Writing**
- Plain language, short sentences, no emojis. Full commands that can be pasted.
- Status only in [STATUS](docs/STATUS.md), open work only in [NEXT_TASKS](docs/NEXT_TASKS.md), facts in [HARDWARE](docs/HARDWARE.md), traps in [LESSONS](docs/LESSONS.md) with two lines each. `docs/evidence/` is for faults that are open or records that something still rests on.
- No new handoff files in main.
