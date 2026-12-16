# KelaPadUI agent factory

Repo-specific skills, agents and workflows for routine work on KelaPadUI
Enhanced. Everything starts by hand and nothing commits, pushes, posts, or
ships: each run ends with a short summary and an in-game test checklist, as
AGENTS.md requires ("The user tests in game; you do not ship").

## Kickoff

| Command | Does | Workflow |
| --- | --- | --- |
| `/kpui-bugfix <#issue or text>` | Find the cause, fix it, review it blind, add a release note | `kpui-bugfix` (runs `kpui-build`) |
| `/kpui-feature "<description>"` | Plan (you approve `plan.md`), then build one phase at a time | `kpui-feature` (runs `kpui-build`) |
| `/kpui-triage` | Classify open GitHub issues (ESOUI comments are mirrored there) and suggest the next command | `kpui-triage` |
| `/kpui-compat` | Base-game (live and PTS), dependency, and add-on conflict checks | `kpui-compat` |

## How a build runs (`kpui-build`, a workflow in `.claude/workflows/kpui-build.js`)

1. Scout (Haiku) writes `context.md`: files, line ranges, AGENTS.md rules, helpers to reuse.
2. Router (Haiku) rates the work S, M or L and lists risk tags (see [routing.md](routing.md)).
3. For M and L, a planner (Sonnet; Opus for L) writes `plan.md`.
4. The implementer (Sonnet; Opus for L) edits and runs the gates until they pass
   (at most five rounds). Then a gates agent (Haiku) runs `_tools/factory_gates.py`,
   and the workflow trusts only that: the changed files come from `git status`, and
   the audit, `lua_names.py` (which parses every changed Lua file) and the ESOUI
   rules (`esoui_rules.py`) must pass. No
   change escalates; failing gates go back to the implementer as a finding.
5. Blind review in parallel: correctness (the other model family from the
   implementer), conventions (Haiku), strings (Haiku, only when `en.lua` changed).
   Reviewers see the diff and `plan.md`, never the implementer's reasoning.
6. A refuter (Sonnet) tries to disprove each finding; findings need evidence.
7. The judge (Sonnet) sends confirmed important findings back to step 4 (at most
   three rounds), or returns a summary, a one-line release note for players, and
   the in-game checklist. The skill appends the note to `docs/UNRELEASED.md`, which
   becomes the next `changelog.txt` entry at release time.

## Files

- `.factory/runs/<id>/` (not in git): `context.md`, `plan.md`, `changes.txt`, `findings.json`.
- `docs/UNRELEASED.md`: release notes for the next version, one bullet per fix or feature.
- `.claude/factory/compat-baseline.json`: the base-game commit, API version and dependency versions last accepted by `/kpui-compat`.
- `.claude/skills/` (the four `/kpui-*` skills), `.claude/workflows/` (`kpui-build.js` and the bugfix and feature workflows), and `.claude/agents/` (the role agents named above).
- [review-rubric.md](review-rubric.md): what each reviewer checks and how a finding must be backed.
- [routing.md](routing.md): difficulty, risk tags, and which model and effort each role uses.
- Scripts the agents run instead of reasoning: `_tools/lua_names.py`, `esoui_rules.py`, `l10n_review.py`,
  `game_terms.py`, `compat_scan.py`, `sv_inspect.py`, `factory_gates.py`, plus `audit_addon.py` and `translate_kpui_lang.py`.

Start from a clean working tree: the reviewers judge `git diff`, so unrelated
uncommitted edits would be reviewed as part of the run.
