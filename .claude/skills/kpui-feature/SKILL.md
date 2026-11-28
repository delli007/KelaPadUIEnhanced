---
name: kpui-feature
description: Build a KelaPadUI Enhanced feature with the factory - plan first for approval, then one phase at a time with blind multi-agent review and an in-game test between phases. Never commits.
argument-hint: "\"<feature description>\" | continue <run id> [phase]"
disable-model-invocation: true
---

Build a feature with the factory (see `.claude/factory/README.md`). Input: $ARGUMENTS

**New feature** (the input is a description):

1. Preflight: `git status --porcelain` must be empty, or ask the user to stash, commit,
   or stop. Make `.factory/runs/<date +%Y%m%d-%H%M>-<slug>/`.
2. Run the saved workflow `kpui-feature` with
   `{ "run": "<run folder>", "task": "<description>", "stage": "plan" }`.
3. Save the returned `route` to `<run>/route.json`. Show the user the plan `summary`,
   the phases (number, title, one line of scope), the open questions, and the path to
   `plan.md`. Ask them with AskUserQuestion to approve phase 1, revise the plan, or
   stop. To revise, edit `plan.md` with their answers (keep it short) and ask again.
4. On approval, run `kpui-feature` again with
   `{ "run": ..., "task": ..., "stage": "build", "phase": 1, "route": <route.json> }`.
5. If `releaseNote` is not empty, append it as a `- ` line in `docs/UNRELEASED.md`
   (one line per feature: on later phases, rewrite that feature's line rather than
   adding another). Show the build `summary`, the release note and the `checklist`. Stop there: the user tests the phase in
   game (AGENTS.md). Tell them to run `/kpui-feature continue <run id> 2` afterwards.

**Continue** (`continue <run id> [phase]`): check the tree is clean except for the
previous phase's changes (ask the user to commit those first), read
`<run>/route.json`, and run step 4 with the given phase (default: the next one).

Never commit, push, post, or run the translation script; release chores wait for release.
