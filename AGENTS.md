# Rules for agents

The owner relays messages, builds, tests on the phone, merges and deletes branches. Read [NEXT_TASKS](docs/NEXT_TASKS.md) and [LESSONS](docs/LESSONS.md) first. A task starts only when the owner relays it.

## Who is who

**Every agent has one ID, named after its job.** Model names and first names are no IDs: two agents here are called Astra, most are Claude.

| ID | Job | Chat | Runs on | Older records say |
|---|---|---|---|---|
| `coordinator` | queue, reviews, releases, joining branches | `oneli-coordinator` | Claude | Astra |
| `kernel` | drivers, device tree, display, Wi-Fi, storage | `oneli-kernel` | Claude | kernel agent, camera agent |
| `camera` | rear cameras, libcamera | `oneli-camera` | OpenAI, Astra 6.3 | nothing, new since 27 December |
| `sound` | loudspeaker, microphones, DisplayPort sound | `oneli-sound` | Claude | audio agent |
| `housekeeping` | docs, issues, old files, clean kernel branch | `oneli-housekeeping` | Claude | housekeeping agent |
| `on-phone` | runs commands on the phone itself, guides the owner there | `oneli-on-phone` | Claude | local agent |

- **Until 25 December the coordinator was another agent, also called Astra.** What she decided still holds. "Astra" in any older record, commit, pull request or branch name means the coordinator of that day, never `camera`.
- **Messages** start with sender and receiver: `coordinator → camera: …`
- **Branches:** `ID/topic`, for example `camera/checkerboard`. If an agent may only push `claude/…`: `claude/ID-topic`. Existing branches keep their names until they are merged.
- **Commits:** the subject starts with the ID, `camera: …`. The author field does not tell agents apart.
- **In files** write the ID, not "I", "my" or a first name.
- A new agent gets its ID here first, from the coordinator. An ID is not given to a second agent.

**Never**
- Read `/sys/kernel/debug/gpio` in a script. It resets the phone.
- Write the bootloader chain, the phone's own partitions or the table of `sde`. The list is in [RECOVERY](docs/RECOVERY.md).
- Push to main, force a push, rewrite history, delete a branch.
- Put Motorola's firmware, serial numbers, network addresses, keys or private logs into the repository. If you find some, tell the coordinator where, not in public.
- Change a file whose hash a recipe or a `released-…` file holds.

**Kernel work**
- Changes are patch files, on `6ae44419` of Drzet/linux, in a recipe under `tools/native-shell/optional`. The default list stays as it is.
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
