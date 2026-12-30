# AGENTS.md

KelaPadUI Enhanced (folder and manifest `KelaPadUIEnhanced`): an Elder Scrolls Online
gamepad-UI add-on (Lua 5.1, API 101051, `LibSets` required). This folder is the live installed
add-on, so edit in place. There is no build step or test runner. This is the only instruction
file for agents: do not add a `CLAUDE.md`, because Claude Code would then read that instead.

Each rule below exists because breaking it shipped a bug or drew an ESOUI review comment.

## Working method

- **The user tests in game; you do not ship.** Edit, run `python _tools\audit_addon.py` (must
  print `AUDIT PASSED`), then stop. Commit or push only when asked. Propose large changes first,
  and split them into phases that are tested one at a time.
- **Release chores wait for the release; translations wait for the commit.** In development do
  not touch `changelog.txt`, `README*`, the version fields or any locale file except
  `kpui_lang/en.lua`. Log each user-facing change as one bullet in `docs/UNRELEASED.md`. The
  release steps are in `docs/RELEASING.md`.
- **At a commit** (when the user asks for one):
  - If an `en.lua` string or a language was added or changed, run the translation script first
    (see "Strings").
  - For a new feature, add a short summary to "New in the next version:" at the top of "At a
    glance" in `README.md`, between `<!-- bbcode-skip -->` and `<!-- /bbcode-skip -->` so ESOUI
    does not announce it early. At the release it becomes "New in <version>:" without the
    markers. Each release keeps its own paragraph, newest first.
- **Diagnostics for a new feature.** While it is being tested, keep `kpui_core/kpui_diag.lua`
  enabled in the manifest (`/keladiag`) with a section for it. Remove the extra logging and
  disable the file again at commit or cancel.
- **Everything git tracks is public, and the zip goes to every player.** No credentials, email
  addresses, real names, paths from someone's computer or private-message text in tracked files
  or commit messages (`_tools/privacy_check.py` finds what a script can). The zip holds only what
  `_tools/package_addon.py` lists.
- **Prove every API, constant, event, font and template exists before using it:** grep the base
  game (below). A missing global is a silent `nil`; a missing font becomes a tiny default.
- **Check library signatures in the library's own source** (sibling folders such as `..\LibSets`,
  `..\ArkadiusTradeTools`). Use only a library's public table.
- **Before deleting "dead" code, grep the whole add-on for the name,** also as part of a `..`
  concatenation.
- **Editing with scripts:** keep each file's line endings (`newline=""` in Python).
- Deferred work goes in `TODO.md`. The words `TODO`, `FIXME`, `HACK` and `XXX` in a Lua or XML
  comment fail the audit.
- **Changelog voice:** short, friendly bullets about what the player sees; no file or function names.

## Code rules

- **One global: `KelaPadUI`,** with PascalCase fields. Everything else is `local`; every file
  starts with `local KelaPadUI = KelaPadUI`. The only other globals are the two saved variables,
  `SafeAddString`, the `ZO_CRAFTING_TOOLTIP_STYLES` copy and the `KELA_*` string ids. Never own a
  name the game defines (`ZO_*`, `SI_*`). `lua_names.py` checks this.
- **Files:** add each new one to `KelaPadUIEnhanced.txt`, which is the load order;
  `KelaPadUI.lua` stays last. One module per feature in `kpui_features/`, with a subfolder when it
  has several files. Static data goes in `kpui_data/`.
- **Startup:** register events, hooks, scene callbacks and slash commands inside a
  `KelaPadUI.Setup*()` function called from `KelaPadUI_OnLoaded`, never when a file loads. Startup
  is eager; do not add lazy loading for sets or trading history.
- **UI is built in Lua** (`WINDOW_MANAGER:CreateControl`, `CreateControlFromVirtual` for core
  templates, `ZO_ObjectPool`, `KelaPadUI.Const.TextStyles`). There is no XML, and
  the audit fails on any. A list row or dialog that needs a template by name uses one of the game's.
- **Never initialize a game control a second time** (`CreateControlFromVirtual` already runs the
  template's own setup). A tooltip set up twice shares its text with every tooltip in the game and
  empties them all when it is cleared.
- **Names are shared with every installed add-on:** prefix controls and templates with `Kela` or
  `KPUI_`. When recycling pooled controls, reset anchors, colors and texture coords.
- **Sizes come from the content,** not from magic offsets.
- **User text and game names are plain text, never Lua patterns:**
  `zo_plainstrfind(zo_strlower(a), zo_strlower(b))`.
- **Saved data:** store codes and ids, not text or icons. Data that differs between servers goes
  through `KelaPadUI.GetServerSaved()`. Never create `KelaPadUIEnhanced_SV` by hand or mutate
  `KELA_SETTINGS_DEFAULTS`.
- **Tables:** `pairs` order is random, `#` is unreliable on tables with gaps, and `ipairs` stops at
  the first nil. Sort before showing or saving.
- **Lua limits:** no `goto`, bit operators, `//`, `io`, `package` or `coroutine`; use `unpack`. A
  function may use 60 upvalues and 200 locals.
- **Player state** is not ready at `EVENT_ADD_ON_LOADED`; read it from `EVENT_PLAYER_ACTIVATED` on
  or when first needed.
- **Optional add-ons** can be missing or load later: check their global at each use, never `assert`.

### Settings

IDs, blocks and the steps to add one are in `docs/SETTINGS.md`. Read and write through
`KelaPadUI.GetSettingBool` / `GetSettingNumber` / `SetSetting`. Never reuse a shipped id: list it
in `KELA_RETIRED_SETTING_IDS`. A row's `enabled` may be a function; read it with
`KelaIsSettingEnabled(data)`.

### Strings

- Add user-facing text to `kpui_lang/en.lua` only (UTF-8, no BOM) and read it as
  `GetString(KELA_FOO)`. A quoted name returns nothing. `GetString("KELA_PREFIX", n)` is valid and
  needs the prefix in the audit's `DYNAMIC_STRING_PREFIXES`.
- Use the game's own words for game terms: `python _tools\game_terms.py "<term>"`.
- At a commit, run `python _tools\translate_kpui_lang.py --all`, then `--check --all`, and read the
  new lines: machine translation gets words wrong. Pin those in `OVERRIDES` in the script. The
  other locale files are generated; never edit them.
- Keep spacing and punctuation that matters in code, not at the end of a string.

### Shared helpers worth knowing

- The game's own first: `ZO_DeepTableCopy`, `ZO_ShallowTableCopy`, `ZO_DeepAcyclicTableCompare`,
  `zo_roundToNearest`, `GetDateStringFromTimestamp` (already local time).
- `kpui_core/kpui_utils.lua`: `CompareLink` (same item, whatever the link style),
  `LocalizedFormatNumber`, `GetServerSavedTable`, `ApplyTextStyle`, `ResolveText` (string, string id
  or function), `LogMessage(level, format, ...)`. For a full-screen screen: `CreateScreenControls`
  and `AddScreenFragments`.
- `kpui_core/kpui_dialogs.lua`: `RegisterGamepadDialog`, `ParametricSelectBackButtons`,
  `ShowConfirmDialog`. For a filter menu: `RegisterFilterDialog` with `FilterSearchRow`,
  `FilterCheckboxRow` and `FilterClearRow`. A text field row's callback: `FocusDialogEditBox`.
- `kpui_core/kpui_gamepad_browser.lua`: `GamepadBrowser`, filters and a sortable table for any data
  source (Sets, Loot Log, Collectibles Tracker, Raidificator, Character Knowledge). The comment
  at its top lists what a source can define. Build filters with
  `SearchFilter`, `ChoiceFilter`, `ToggleFilter`, `WithHeader`, `GetQualityOptions` and `GetOptionLabel`.
- `kpui_core/kpui_gamepad_sheet.lua`: `Sheet` and `GamepadSheetScreen`, a list and a scrolling
  panel (Fight Stats).
- `KelaPadUI.TradingHouse`, `KelaPadUI.GetItemPrices` and `GetDeal`, `KelaPadUI.DungeonInfo.Get(zoneId)`, `KelaPadUI.GetDailyResetBoundary`,
  `KelaPadUI.GetPledgeZoneId`.

## Hooks and core safety

- `SecurePostHook` only, for core functions. Hook the class when it is global, and the object only
  when its class is file-local.
- Never replace a base-game method or copy its body; adjust its result in a post-hook. The few
  deliberate exceptions are in `REPLACED_BASE_METHODS`. `ZO_PreHook` needs a reason in
  `PREHOOK_REASONS`.
- Never hook a dialog show function or a keybind dispatcher, and never define or hook
  `UpdateDirectionalInput`. Add-on code there makes the game's own private calls fail for the rest
  of the session. `docs/DEVELOPMENT_NOTES.md` has the reasons and what to do instead.
- Register dialogs with `KelaPadUI.RegisterGamepadDialog`, never
  `ZO_Dialogs_RegisterCustomDialog`.
- Use `SafeAddString`; never assign an `SI_*` name.

## ESOUI rules

ESOUI asks uploads to follow its "rules & best practice"
(<https://www.esoui.com/forums/showthread.php?t=10790>) and a moderator scans each release zip.
`_tools/esoui_rules.py` checks what a script can; the audit fails on its errors. Exceptions are
lists in that script, each with a reason. Decisions are in `docs/ESOUI_RULES.md`.

- **Manifest:** `DependsOn` with `>=version`, at most two `APIVersion` values, no LibStub and no
  bundled libraries.
- **Credits:** name the source of any code, data or id taken from elsewhere in a comment, in the
  README Credits and in `CREDITED_SOURCES`, in the same change. The README starts with the AI
  disclosure and the `Requires:` line.
- **Chat:** no unprompted output; use LibDebugLogger. Print only when the player asked for it or a
  setting turns it on (`CHAT_OUTPUT_ALLOWED`). Never send chat for the player.
- **Events:** filter high-frequency events with `AddFilterForEvent`, all filters in one call (a
  second call replaces the first), and one registration per value. Do not test again in the
  callback what the filter does, and never register one callback both with and without a filter.
- **No polling** where an event or callback exists.
- **No needless tests:** no existence test on something the game always defines, and no `or`
  fallback after an API call that always returns a value. If you cannot verify a name, ask the user
  to check it in game (`/script d(NAME)`) instead of adding a guard.
- **No `pcall`.** For another add-on, check that its global and the function exist, then call it. Do not
  wrap our own code: an error has to show, or nobody can report it. Only the diagnostics file, which
  is off in a release, may use it; the audit fails on any other.
- **Textures** (`.dds`) are DXT5 with mipmaps; the check fails on any other format.
- **A new review comment** becomes a decision in `docs/ESOUI_RULES.md` and, when possible, a check.

## Must stay true

- **Add-on identity:** the folder name, the manifest file name and `KelaPadUI.name` are identical.
  Never rename it back to `KelaPadUI`, the abandoned original; the two cannot run together.
- Gamepad UI only; features show information or shorten a path, never automate gameplay.
- Trading works with any mix of TTC, ATT and Master Merchant, and with none.
- The larger text sizes: `RedefineTooltipStyles` in `kpui_core/kpui_tooltip_styles.lua` and the
  `SetFont` calls in the row setups make the game's own text easier to read.
- Keep the five tooltip types, the `QUAD1*` styles, `GetStyleHeaderLine`, the flattened settings
  list, and the KELAPADUI menu entry directly below Options (do not renumber `ZO_MENU_ENTRIES`).

## Base-game source (read-only; grep it, never read it whole)

`..\..\..\esoui-sourcecode` from this folder:

- `ESOUIDocumentation.txt`: every API function, event and constant.
- `esoui\ingame\<area>\gamepad\`: the gamepad UI per area. `esoui\libraries\zo_*`: shared classes.
- `esoui\lang\<code>_client.lua`: the game's strings (`SI_*`).
- Example: `rg -n "ZO_GamepadTradingHouse_Browse" ..\..\..\esoui-sourcecode\esoui\ingame\tradinghouse`

## Layout and commands

- `KelaPadUI.lua` startup, `kpui_core/` shared code, `kpui_features/` features, `kpui_data/` data,
  `kpui_lang/` strings, `_tools/` checks, `docs/` notes, `.claude/` agent factory.
- `python _tools\audit_addon.py`: every static check, after every change.
- `python _tools\lua_names.py`: undefined names and stray globals in changed files (`--all`).
- `python _tools\esoui_rules.py`: ESOUI's rules (`--report` before a release).
- `python _tools\package_addon.py --check`: what the zip would hold.
- `python _tools\l10n_review.py`: changed strings beside each translation.
- `python _tools\compat_scan.py all`: game, library and add-on conflicts.
- `python _tools\sv_inspect.py`: what Fight Stats saved (`--log <n>` for a full fight log).
- Agent factory, started only by the user: `/kpui-bugfix`, `/kpui-feature`, `/kpui-triage`,
  `/kpui-compat` (`.claude/factory/README.md`).

## Read when the task touches it

- `docs/DEVELOPMENT_NOTES.md`: pitfalls in detail, how the trickier features work, in-game checks.
- `docs/SETTINGS.md`: setting ids and how to add one. `docs/TRADING_HOUSE.md`: trading.
- `docs/RELEASING.md`: release steps and ESOUI upload. `docs/ESOUI_RULES.md`: review decisions.
- `docs/FEEDBACK.md`: ESOUI comments copied to GitHub issues. `TODO.md`: open work.
