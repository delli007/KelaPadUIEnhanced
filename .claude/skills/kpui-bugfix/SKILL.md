---
name: kpui-bugfix
description: Fix one KelaPadUI Enhanced bug, from a GitHub issue number or a description, with blind multi-agent review. Ends with a summary, a release note for the next version, and an in-game test checklist; never commits.
argument-hint: "<#issue or description>"
disable-model-invocation: true
---

Fix a bug with the factory (see `.claude/factory/README.md`). The input is: $ARGUMENTS

1. Preflight, from the add-on folder:
   - `git status --porcelain`. If anything is listed, ask the user whether to stash it,
     commit it, or stop: the reviewers judge `git diff`, so unrelated edits would be
     reviewed too. Do not continue until the tree is clean or the user says to.
   - Work out a run id: `date +%Y%m%d-%H%M` plus a short slug from the input
     (`bug-42` for an issue). Create `.factory/runs/<id>/`.
2. If the input starts with `#` or is a number, pass it as `issue` (a number) and
   any remaining text as `task`; otherwise pass the whole input as `task`.
3. Run the saved workflow `kpui-bugfix` with args
   `{ "run": ".factory/runs/<id>", "task": "...", "issue": <number or omit> }`.
   Do not read the run folder while it works.
4. When it returns:
   - `done`: if `releaseNote` is not empty, append it as a `- ` line under the list in
     `docs/UNRELEASED.md` (add an issue reference like `(#42)` when there was one).
     Show the `summary`, the release note, and the `checklist`; ask the user to
     /reloadui and work through the checklist.
   - `escalate`: show the `summary` and say why (the `reason`); add no release note.
   Do not commit, push, comment on the issue, or start another run.
