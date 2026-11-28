---
name: kpui-triage
description: Triage open KelaPadUI Enhanced GitHub issues (ESOUI comments are mirrored there) - classify, find duplicates, and suggest the next /kpui-bugfix or /kpui-feature command. Drafts replies but never posts.
argument-hint: "[max issues, default 10]"
disable-model-invocation: true
---

Triage open issues with the factory (see `.claude/factory/README.md`). $ARGUMENTS

1. List the open issues, skipping the ESOUI comments feed issue:
   `gh issue list --state open --limit 100 --json number,title,labels`
   Keep the newest N (from the input, default 10) that are not labelled `triaged`;
   count the rest as skipped.
2. Make `.factory/runs/<date +%Y%m%d-%H%M>-triage/`.
3. Run the saved workflow `kpui-triage` with
   `{ "run": "<run folder>", "issues": [{ "number": n, "title": "..." }, ...], "skipped": <count> }`.
4. Show the returned table and the report path. Ask the user which suggestion to start,
   if any. Do not post the draft replies, add labels, or close issues unless the user
   asks for that specific action.
