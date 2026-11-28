---
name: kpui-compat
description: Check KelaPadUI Enhanced against base-game UI updates (live and PTS), its dependency add-ons, and other installed add-ons that hook or name the same things; each risk is verified. Updates the baseline only when the user accepts.
argument-hint: "[max items, default 12]"
disable-model-invocation: true
---

Run the compatibility checks (see `.claude/factory/README.md`). $ARGUMENTS

What is checked (`_tools/compat_scan.py`):
- **Base game:** the `esoui-sourcecode` clone is fetched (never pulled or changed) and
  compared from the accepted commit to `live` and to `pts`: names we use that were
  removed, changed files that define names we use or functions we hook, a new API version.
- **Dependencies:** every add-on in `DependsOn` / `OptionalDependsOn` that is installed:
  version changes since the baseline, and every `Lib.Name` / `Lib:Name` we call that its
  source no longer defines.
- **Add-on conflicts:** other installed add-ons hooking the same functions as us,
  defining our globals or control names, or known clashes such as the original KelaPadUI.

Steps:
1. Make `.factory/runs/<date +%Y%m%d-%H%M>-compat/`.
2. Run the saved workflow `kpui-compat` with `{ "run": "<run folder>", "maxItems": <input or 12> }`.
3. Show the returned table, the number of `breaks`, and the report path.
4. If there are no `breaks`, ask the user whether to accept the new baseline; only on a
   yes run `python _tools/compat_scan.py accept`. When the API version moved, remind them
   that `## APIVersion` and `_tools/esoui_compat.py` need the new pair at release (AGENTS.md).
5. For each `breaks` item, suggest `/kpui-bugfix "<item>"`; do not start it yourself.
