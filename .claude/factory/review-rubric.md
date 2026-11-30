# Review rubric

Every reviewer reads the change with `git diff -- <files in changes.txt>` and the
spec in `plan.md` (or the task in `context.md` for a small fix). Reviewers never
see how or why the implementer did something; judge the code as it is.

## A finding must have evidence

Each finding gives `file`, `line`, the claim, and `evidence`: a quoted line from
the ESO API list (`../../../esoui-sourcecode/ESOUIDocumentation.txt`), the base-game
source, a library's own source (sibling folders such as `../LibCombat`), or the
output of a script (`_tools/lua_names.py`, `_tools/audit_addon.py`,
`_tools/game_terms.py`). A finding without evidence is dropped.

`severity`: `important` (wrong behaviour, an error, a broken AGENTS.md rule that
caused bugs before) or `nit` (style, naming, a comment). Unsure means `nit`.

## Correctness

- Every API, constant, event, font, template and string id used exists: grep the
  API list and the base-game source. A missing global is nil and fails silently.
- Library calls match the library's own source (argument order, fields, events).
- Logic: nil paths, empty tables (`#` on gaps, `ipairs` stopping at nil), loops,
  off-by-one, a state that is reset or never reset, timing (`EVENT_PLAYER_ACTIVATED`
  vs load, a measurement taken before layout).
- Saved data stays readable by old records; codes are stored, not display text.

## Conventions (AGENTS.md)

- Every variable `local`; globals only with Kela/KPUI_/KELA_ and only when another file needs them.
- User text and game names are plain text, never Lua patterns (`zo_plainstrfind`).
- No hooks on dialogs or keybind dispatchers; dialogs through `KelaPadUI.RegisterGamepadDialog`.
- UI in Lua, no new XML; sizes from content, not magic offsets.
- User-facing text through `KELA_*` ids in `en.lua`, read with `GetString(KELA_FOO)`.
- No TODO/FIXME/HACK/XXX markers; no `SI_*` assignments.
- New files in `KelaPadUIEnhanced.txt`; static data in `kpui_data/`.
- A removed `== nil` guard on a game name is important when the test server defines
  that name (`git -C ../../../esoui-sourcecode grep -n <name> origin/pts`): the guard
  turns a workaround off once the game ships the fix.

## Strings (`en.lua` changed)

- Short, plain English; the game's own term where one exists (`_tools/game_terms.py`).
- Placeholders (`<<1>>`) and plural forms valid; no spacing or punctuation that the
  code relies on at the end of a string.
- Translations are a release chore: the locale files must not have changed.
