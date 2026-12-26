# AGENTS.md

KelaPadUI Enhanced (folder and manifest `KelaPadUIEnhanced`) is an Elder Scrolls
Online gamepad-UI add-on (Lua 5.1, with frozen legacy XML templates). This folder
is the live installed add-on; ESO loads it directly, so edit files in place.
There is no package manager or test runner. A static audit and a packaging script
live in `_tools/`, and GitHub Actions runs both (see `docs/RELEASING.md`).

## Working method (read this first)

The rules below come from real bugs found in review. Follow them literally;
each one exists because the shortcut it forbids shipped a defect.

- **The user tests in game; you do not ship.** Edit files in place, run the
  audit, then stop and ask the user to test. Commit or push only when the user
  says so. Split large work into phases and stop after each one.
- **Release chores wait for the release; translations wait for the commit.**
  While a version is in development, do not edit `changelog.txt`, `README.md`,
  `README.bbcode`, or the version fields, and do not polish docs for a feature
  that may still change. Add new strings to `en.lua` only (English loads first,
  so a locale without them shows English) and keep the audit passing. Note each
  user-facing change as one bullet in `docs/UNRELEASED.md` instead. Do the
  release chores in one pass when the user says it is time to release. When the
  user asks for a commit and the change added or edited an `en.lua` string (or
  added a lang file), first run the translation script (see "Strings" below) so
  the commit carries the new strings in every language; do not run it before
  that, and skip it when no string changed.
- **Diagnostics for a new feature.** While a new feature is being tested, keep
  `kpui_core/kpui_diag.lua` enabled in the manifest (`/keladiag`), give the
  feature a section there, and log its steps through LibDebugLogger. Remove the
  extra logging and disable `kpui_diag.lua` again when the feature is committed
  or cancelled.
- **Prove every API exists before using it.** The base-game UI source is at
  `..\..\..\esoui-sourcecode\esoui` (read-only) and the full API list is
  `..\..\..\esoui-sourcecode\ESOUIDocumentation.txt`. Grep both. Things that
  looked plausible and did not exist: `C_AddOns` (a WoW API), `ID_STONEFALLS`
  and other zone constants, the font `ZoFontGamepadCondensed22`, and core
  `ZO_Tooltip:LayoutCollectible`. A missing global is `nil` and fails silently;
  a missing font falls back to a tiny default.
- **Check library signatures in their own source.** Libraries and optional
  add-ons are sibling folders (`..\LibSets`, `..\ArkadiusTradeTools`,
  `..\TamrielTradeCentre`). `LibSets.GetSetItemId(setId, isNoESOSetId,
  equipType)` once received the equip type as the second argument for years.
  `LibSets.GetDungeonZoneData(zoneId)` returns nothing for any zone in LibSets
  9040 (its helper passes a boolean to `select`); read
  `LibSets.GetAllDungeonZoneIdData()[zoneId]` instead.
- **Before deleting "dead" code, grep the whole add-on for the name**, including
  after `..` concatenation and inside other features. `GetATTPriceStats` looked
  unused inside trading but the item tooltip called it.
- **User text and game names are plain text, never Lua patterns.** Use
  `zo_plainstrfind(zo_strlower(haystack), zo_strlower(needle))`. A `%` or `(`
  in a search box raised "malformed pattern"; `string.find(name, "I")` cut
  "Imperial City" in half.
- **Every variable is `local`.** An implicit global leaked a stack count from
  the trading house into the smithing tooltip. After editing, scan for globals
  assigned without `local` (`python _tools/lua_names.py`). The add-on has one
  global table, `KelaPadUI` (an ESOUI moderator asked for this): anything
  another file needs is a field of it (`KelaPadUI.SetupTooltips`,
  `KelaPadUI.Setting.PANEL_*`, `KelaPadUI.Const`), named without the prefix in
  PascalCase. The only other globals are `KelaPadUIEnhanced_SV` (and its old name
  `kpuiSavedVariables`, see below), `SafeAddString`,
  the `ZO_CRAFTING_TOOLTIP_STYLES` copy, and the `KELA_*` string IDs. The frozen
  XML bodies call `KelaPadUI` fields (`KelaPadUI.SetsOnInitialize(self)`), not
  globals; `lua_names.py` fails on any other, and the audit fails when a name that moved into the
  table is used bare again. A field read of a missing member is caught by
  `lua_names.py` too, as is a function over Lua 5.1's 60-upvalue or
  200-local limit.
- **Store codes in saved variables, not presentation.** Listing results were
  stored as icon markup with a folder path, so a folder rename broke every
  saved entry. Save a code and map it to text or an icon when drawing.
- **Size controls from their real content.** Do not paper over overlap with
  magic offsets (`offsetY = 35 when two rows`); set the height from the rows
  shown. Shared spacing lives in named constants (for example
  `KPUI_SECTION_GAP` in `kpui_tradinghouse_shared.lua`).
- **Settings rows may use functions.** A row's `enabled` or `visible` can be a
  function; read `enabled` through `KelaIsSettingEnabled(data)`.
- **Strings:** add to `en.lua`. When the user asks for a commit and a string was added or changed (not before; see
  "Release chores wait for the release; translations wait for the commit"), run
  `python _tools\translate_kpui_lang.py --all` and
  `python _tools\translate_kpui_lang.py --check --all`. Read the new lines in
  the other locale files: machine translation turned "characters" into
  "letters" and dropped trailing spaces. Pin a wrong translation in `OVERRIDES`
  in the script, and keep spacing and punctuation that matters in code, not at
  the end of a string. Strings read as `GetString("KELA_PREFIX", n)` need the
  prefix in the audit's `DYNAMIC_STRING_PREFIXES`.
- **The word TODO in any Lua/XML comment fails the audit**, even in prose.
- **Editing with scripts:** detect each file's line ending and write it back
  unchanged (`newline=""` in Python). Shell heredocs break on quotes; write a
  long snippet to a scratch file first. After any scripted edit, run a Lua parse
  check before moving on.
- **Changelog voice:** short, friendly, user-facing bullets, one per area of
  the game, no internal file or function names.

## Add-on identity

- The identity is three strings that must stay identical: the folder name, the
  manifest filename, and `KelaPadUI.name`. `_tools/audit_addon.py` derives
  `ADDON_NAME` and fails when the folder, manifest, `name` field, or an
  `EVENT_MANAGER` namespace disagrees.
- Add-on managers (Minion, ESOUI) match an installed add-on by folder name plus
  manifest filename. Changing either one makes the add-on look new to them, so
  every rename needs a changelog note telling users to delete the old folder.
- Never rename it back to `KelaPadUI`. That folder is the abandoned original;
  both add-ons define the `KelaPadUI` global (and wrote `kpuiSavedVariables`), so
  loading both corrupts settings. `KelaPadUI.lua` refuses to initialize while
  the original is loaded and shows a gamepad dialog instead.
- The saved variables are `KelaPadUIEnhanced_SV`. Until 3.0.2 they were
  `kpuiSavedVariables`, the original add-on's name; the manifest still declares
  it and `MigrateSavedVariables` in `KelaPadUI.lua` moves the table on the first
  load, so keep both declared and the migration in place. Do not declare the retired
  `kpuiSavedVariablesBuyingData` / `kpuiSavedVariablesListingData` again.

## Verification

- Run the static audit after every change:

  ```powershell
  python _tools\audit_addon.py
  ```

  It checks manifest files, add-on identity, Lua syntax, XML, KELA string
  coverage, retired references, TODO markers, `SI_*` assignments, setting ID
  allocation, version consistency, encoding damage, broken quoted `GetString`
  calls, optional dependencies, virtual templates, LibSets API compatibility,
  forbidden dialog hooks, and the ESOUI add-on rules (`_tools/esoui_rules.py`;
  see "ESOUI rules" below). It prints `AUDIT PASSED` only when no hard errors
  remain; undefined or unused KELA IDs are reported separately.
- The audit's Lua check looks for `LUA53` in the environment first, then
  `lua53.exe` from the sibling `ArkadiusTradeTools\ArkadiusTradeToolsExports`
  folder, then `lua5.3` on `PATH` (which is what CI installs). If none is found,
  the audit reports failure instead of skipping the check.
- For a quick single-file parse check:

  ```powershell
  npx.cmd --yes luaparse path\to\file.lua
  ```

- There is no automated in-game test. Run `/reloadui`, then exercise the
  affected feature. The manual checklist is in `docs/MAINTENANCE.md`.

## Load order and wiring

- `KelaPadUIEnhanced.txt` is the load order. Add every new Lua/XML file there.
  `KelaPadUI.lua` stays last; it initializes settings and gated features on
  `EVENT_ADD_ON_LOADED`. The `KelaPadUI` table itself is created at the top of
  `kpui_core/kpui_constants.lua`, the first add-on file after the language
  strings, because every later file reads it while loading.
- `kpui_core/` holds shared settings, constants, utilities, and tooltip code.
  `kpui_features/` holds feature modules. Group multi-file features in their own
  subfolders; keep single-file features at the feature root. Base-game
  workarounds live in `kpui_features/fixes/` and are gated from the Fixes and
  Patches panel (`7600`). The trading-house split is load-ordered (history,
  shared, hooks, tooltips, data, controls).
- Static data belongs in `kpui_data/`, not in feature modules. Generated data
  (antiquity leads, rewritten by `_tools/generate_antiquity_lead_data.py`) lives
  there too.
- Shared helpers worth knowing before writing new ones: `KelaPadUI.CompareLink` (item
  identity, ignoring link style), `KelaPadUI.LocalizedFormatNumber`,
  `KelaPadUI.ApplyTextStyle` / `KelaPadUI.ApplyEntryTextStyle`, `KelaPadUI.RegisterGamepadDialog`
  and `KelaPadUI.ParametricSelectBackButtons` (`kpui_core/kpui_dialogs.lua`),
  `KelaPadUI.Sheet` / `KelaPadUI.GamepadSheetScreen` (`kpui_core/kpui_gamepad_sheet.lua`: a
  list on the left and a scrolling character-sheet panel on the right, drawn in
  Lua with pooled controls; Fight Stats uses it),
  `KelaPadUI.GamepadBrowser` (`kpui_core/kpui_gamepad_browser.lua`: filters on the
  left and a sortable core gamepad table on the right for any data source,
  with `SearchFilter` / `ChoiceFilter` / `ToggleFilter` builders; the Loot Log,
  Collectibles Tracker, Raidificator, and Character Knowledge screens use it),
  `KelaPadUI.GetDailyResetBoundary` and `KelaPadUI.GetPledgeZoneId` (dashboard),
  `KelaPadUI.DungeonInfo.Get(zoneId)` and `KelaPadUI.DungeonPanel`
  (`kpui_features/dungeon_finder/`: a dungeon's monster set, style pages, armor
  sets and achievements from LibSets and the game's collections, and the pooled
  Lua-control block the dungeon finder shows them in), and the
  trading-house helpers exported on `KelaPadUI.TradingHouse` in
  `kpui_tradinghouse_shared.lua`.
- Prefer registering hooks and scene callbacks in `KelaPadUI.Setup*()` functions;
  file-scope registration depends on manifest order.
- Startup is eager. Do not reintroduce lazy loading for sets or trading history.

## UI construction: Lua first, XML frozen

- Do not add XML files or XML-defined controls. Build UI in Lua from a
  `KelaPadUI.Setup*()` function with `WINDOW_MANAGER:CreateControl`, `CreateControl`,
  `CreateControlFromVirtual` for core templates, `ZO_ObjectPool` for reusable
  rows, and `KelaPadUI.Const.TextStyles` for text.
- The seven XML files in the audit's `XML_ALLOWLIST` are frozen legacy. Edit one
  only for a fix that cannot be expressed in Lua. A new reusable virtual
  template belongs in `kpui_core/kpui_templates.xml` and is the only allowed
  XML addition; the audit fails on any other XML file.
- XML controls are always created when their file loads, so a settings-gated
  feature still creates its controls and global names when disabled. Lua setup
  can be gated, and its failures surface as Lua errors instead of a client log
  line.
- An XML body that calls Lua (`KelaPadUI.SetsOnInitialize(self)`) runs when the
  game creates that control, so the Lua file that defines the function is
  listed above the XML file in the manifest. The audit checks the definition
  (column 0 of a shipped file) and the order. Use only attributes the base game
  sets on that element; the moderator's XSD run rejects the rest (audit `xml`).

## Adding a feature or setting

- A gated load-time feature needs a setting ID/default in
  `kpui_core/kpui_settings_gamepad.lua`, a `KELA_*` string in
  `kpui_lang/en.lua`, settings metadata/order, and a gated `KelaPadUI.Setup*()` call in
  `KelaPadUI.lua`. See `docs/SETTINGS.md`.
- Most feature toggles are reload-gated; the PS5 button map is the exception.
- Setting IDs are private to `KelaPadUI.Setting.SYSTEM` (`7000`) and named
  `KelaPadUI.Setting.PANEL_*`. Allocate from the
  blocks in `docs/SETTINGS.md`; the audit rejects IDs outside the Kela block,
  duplicates, orphaned IDs, and any ID listed in `KELA_RETIRED_SETTING_IDS`.
  Never reuse a number that has shipped; add it to that table instead.
- Read/write settings through `KelaPadUI.GetSettingBool` /
  `KelaPadUI.GetSettingNumber` / `KelaPadUI.SetSetting`; do not
  write `KelaPadUIEnhanced_SV` directly.
- User-facing text must use `KELA_*` IDs in `kpui_lang/en.lua`. That file is the
  English source and must stay UTF-8 without BOM; localized files
  (`kpui_lang/de.lua`, `fr.lua`, `ru.lua`, `jp.lua`, `es.lua`, `zh.lua`, loaded
  through `kpui_lang/$(language).lua`) may use non-Latin scripts such as
  Cyrillic, Japanese, or Chinese. ESO names locales by client code (`jp`, not `ja`); the translator
  maps client codes to translation-service codes in `BACKEND_CODES`. Prefer the
  game's own wording for game terms: check
  `esoui-sourcecode\esoui\lang\<code>_client.lua`. Read strings with the numeric constant, `GetString(KELA_FOO)`; a quoted name
  (`GetString("KELA_FOO")`) silently returns nothing. See
  `docs/DEVELOPMENT_NOTES.md`. The audit reports undefined or unused KELA IDs.
- Keep the KELAPADUI main-menu entry directly below Options; do not reindex
  `ZO_MENU_ENTRIES`.

## Hooks and core safety

- Use `SecurePostHook` for core functions; ESO has no `SecurePreHook`.
  `ZO_PreHook` / `ZO_PostHook` are only for add-on-owned functions.
- Never replace a base-game method (a `ZO_PreHook` that returns true, or a copy
  of its body). A replacement does not follow the game when the game changes the
  method, and the next update raises Lua errors or drops the new behavior. Let
  the game's method run and adjust its result in a `SecurePostHook`, and add a
  second callback (`list:SetOnSelectedDataChangedCallback` adds one; do not call
  `RemoveAllOnSelectedDataChangedCallbacks`) instead of copying a callback. A
  pre-hook is allowed only to filter data on its way in, or to block a call that
  is itself a base-game bug, with the original running in every other case. The
  tooltip methods this add-on replaces on purpose (`kpui_info_tooltip.lua`) are
  listed in `REPLACED_BASE_METHODS` with a fingerprint of the base body they were
  reconciled with, and the `replaced` check warns when the game changes one.
  Add-on layout functions go in `KelaPadUI.TooltipLayouts`, never on `ZO_Tooltip`.
  Each file that uses `ZO_PreHook` is listed in `PREHOOK_REASONS` in
  `_tools/esoui_rules.py` with why a post-hook cannot do the job (audit
  `prehooks`, an error), and the reason is documented where the hook is.
- A class that the game declares `local` (`ZO_GamepadTradingHouse_BrowseResults`)
  is `nil` as a global: hook its object. `lua_names.py` reports the undefined
  name.
- Never hook `ZO_Dialogs_ShowDialog`, `ZO_Dialogs_ShowGamepadDialog`,
  `ZO_Dialogs_ShowPlatformDialog`, `ZO_Dialogs_ButtonKeybindPressed`, or
  `ZO_GamepadTradingHouse_Dialogs_DisplayConfirmationDialog`. It poisons the
  shared gamepad dialog keybind pool for the rest of the session, and the audit
  fails on these hooks. Use a dialog-owned `setup` function or an add-on scene.
- Never hook a keybind dispatcher (`ZO_KeybindStrip_HandleKeybindDown`,
  `ZO_KeybindStrip_HandleKeybindUp`, `ZO_KeybindStrip:TryHandlingKeybindDown`)
  either. A secure post-hook runs the dispatcher's original body inside the
  engine's `PostHookFunction` trampoline, so every press that reaches it is
  insecure; dialog buttons that fall through to the strip then fail on private
  calls (duel and ready-check accepts raised `CancelTaskbarWindowFlash`). Add a
  keybind button group on the owning scene. The audit fails on these hooks too.
- Never define or hook `UpdateDirectionalInput` (or anything else the engine calls every
  frame from its input loop). `DIRECTIONAL_INPUT:OnUpdate` would call the add-on's
  version, and the game's own stick reading below it then fails on private calls
  (`IsKeyDown`) every frame. To move focus (for example into a search box), call the
  screen's own methods from an add-on event or a redraw instead. The audit fails on a
  definition or hook of it.
- Register add-on dialogs with `KelaPadUI.RegisterGamepadDialog`
  (`kpui_core/kpui_dialogs.lua`), never `ZO_Dialogs_RegisterCustomDialog`. Core
  `buttons` on an add-on dialog grow the shared dialog keybind pool from add-on
  code when it is the first dialog after a reload, with the same result as a
  dialog hook. The audit fails on the direct call.
- Do not leave `TODO` / `FIXME` / `HACK` / `XXX` markers in Lua/XML; record
  deferred work in `TODO.md`.
- Do not assign `SI_*` globals directly; use `SafeAddString`.

## Runtime gotchas

- ESO runs a Havok-flavored Lua 5.1: no `goto`, bitwise operators, or `//`, and
  no `io`, `package`, or `coroutine`. `os.date` and `debug.traceback` are the
  supported escapes. Use `unpack`, not `table.unpack`.
- Never use `pairs` order for UI or saved-data order. `#` returns 0 on a table
  with gaps, and `ipairs` stops at the first `nil`; both silently produce empty
  loops on saved data.
- Keep the `addonName ~= KelaPadUI.name` filter on `EVENT_ADD_ON_LOADED` and
  unregister one-shot events. Do not read player or character state at add-on
  load; it runs before `EVENT_PLAYER_ACTIVATED`.
- Data that differs between servers (trade history, companion progress, the learned reset time)
  goes through `KelaPadUI.GetServerSaved()` / `GetServerSavedTable`, never a top-level key of
  the account-wide table (see `docs/DEVELOPMENT_NOTES.md`, "Saved data per server").
- Saved-variable writes persist on `/reloadui` or logout, not immediately.
  `KELA_SETTINGS_DEFAULTS` is shared; never mutate it. Stored strings are
  length-capped, and the profile-less account bucket is shared across NA, EU,
  and PTS.
- Control names and virtual-template names are global across every installed
  add-on. Prefix them with `Kela`/`KPUI_` and make `CreateControlFromVirtual`
  names unique per parent.
- Optional add-ons can load after us even when listed in `OptionalDependsOn`;
  guard every use of their globals and never `assert` on them.
- Loot Log, Collectibles Tracker, and Raidificator publish no API, so their
  screens read each add-on's own global tables (`LootLog.history`,
  `CollectiblesTracker.data`, `Raidificator.history`). Treat every field as
  untrusted: check types, guard with the availability function, and only read
  (hiding a collectible writes Collectibles Tracker's own hide list, as its
  window does). Never reintroduce LibExtendedJournal: it has no data API.
- Fight Stats listens to LibCombat's public fight-summary callback only (never
  Combat Metrics' `CMX.lastfights`, and never `fight:CalculateFight`, which is
  tied to Combat Metrics' report window). LibCombat tracks combat events while
  anything is registered with it, so the callback is registered only in PvE and
  battlegrounds and unregistered everywhere else; keep Cyrodiil, Imperial City,
  Vengeance, and Jerall Pass out unless a setting and a performance check are
  added. Copy what is needed out of the fight object and drop it.
  The per-skill, buff, stat, and resource detail comes from LibCombat's own
  events (`kpui_features/journals/fightstats/kpui_fight_tally.lua`), registered
  and unregistered together with the summary callback, in battlegrounds too
  regardless of Combat Metrics' light mode. The callbacks only add into
  counters. The one per-event record is the opt-in full fight log
  (`kpui_fight_log.lua`, setting `7422`, off by default): text chunks of at most
  1000 bytes (the game cuts long saved strings), cut at 8 MB per fight and kept
  on the 3 newest fights only. Keep those limits when changing it, and never
  log anything when the setting is off.
  The game names the source of a hit only when you are the attacker or the
  target, so another member's damage and healing cannot be counted from
  `EVENT_COMBAT_EVENT` (saved trial fights showed every member at 0). The
  group's total per enemy comes from LibCombat's units (`groupDamageOut`, kept
  on by a `GROUPRECAP` listener), each member's own DPS and HPS from
  LibGroupCombatStats (registered once for `SKILLLINES`, `DPS`, `HPS`, which
  also shares yours), and members' damage taken from `EVENT_COMBAT_EVENT`
  matched by target unit id (learned from members' `EVENT_EFFECT_CHANGED`): a
  hit on another member has no unit type, so a `COMBAT_UNIT_TYPE_GROUP` target
  filter matched nothing in logged dungeon fights. Keep each registration's filters in one
  `AddFilterForEvent` call, as a second call replaces the first. Enemy debuffs come from both `EFFECTS_OUT` (yours) and
  `GROUPEFFECTS_OUT` (the group's); an effect is up while any of its effect
  slots is. Fight Stats never reads or writes Combat Metrics' settings.
  Synergies used are counted from the synergy cooldown effects gained on you
  (`EFFECTS_IN`; ids in `kpui_data/kpui_fight_effects.lua`): the game has no
  "synergy used" event, and LibCombat's `LIBCOMBAT_EVENT_SYNERGY` is never fired
  (its handler is commented out).
  Death recaps come from LibCombat's `DEATHRECAP` callback (yours and group
  members'), sent up to about 0.7 seconds after the death, so a recap can
  arrive after the fight's summary; the tally then adds it to the fight that
  just ended (and its battleground match). Only codes are copied out (ability
  id, result, amounts, health, source name), capped per death and per fight.
  Registering it turns on LibCombat's death-recap listeners, so it follows the
  same PvE and battleground gate as the other callbacks.
- The buffs and debuffs Fight Stats knows are data in
  `kpui_data/kpui_fight_effects.lua`. Add an ability id only when it is proven
  (another add-on's source or the game); otherwise give the English name and the
  icon file name, which match on every client. Weapon and spell versions of one
  buff are one entry with two aliases, counted at the higher uptime, as the game
  counts weapon and spell damage and critical.
- Use only a library's public table. LibExtendedJournal sets
  `LibExtendedJournalInternal = nil` right after it loads, so code reading it
  saw no tabs and hid its menu entries. Load order is neither alphabetical nor
  controllable; check the real order in `SavedVariables\LibDebugLogger.lua`
  before relying on hooking another add-on's registration.
- Gamepad UI has no readable chat history. Use `LibDebugLogger` for diagnostics;
  keep `CHAT_SYSTEM:AddMessage` for deliberate user output only.
- Do not own globals the game defines (`ZO_*`, `SI_*`, style tables). Keep the
  documented exceptions (`SafeAddString`, the tooltip style copy) as they are.
- Reset anchors, colors, and texture coords when recycling pooled controls, and
  clear cached row arrays before rebuilding.

## Compatibility invariants

- Target API `101051`; `LibSets` is required.
- Gamepad UI only; features are read-only information or UI shortcuts, not
  gameplay automation.
- TTC and ATT are independent optional providers. TTC-only, ATT-only, both, and
  neither must all work.
- Guard optional libraries and add-ons (`LibItemLink`, `LibCustomMenu`, `USPF`,
  `LibDebugLogger`, PersonalAssistant).
- Preserve the five tooltip types, `QUAD1*` styles, `KelaPadUI.GetStyleHeaderLine`, the
  `ZO_CRAFTING_TOOLTIP_STYLES` copy, the flattened settings list, and the
  KELAPADUI entry directly below Options.
- `README.bbcode` (the ESOUI listing description) is generated from `README.md`:
  edit `README.md`, then run `python _tools/readme_bbcode.py`; the audit fails when
  they differ. The generator writes ESOUI's dialect (tables become lists, inline
  code becomes `[font=Courier New][color=#4682B4]`, one `[*]` per line). Text only
  the listing should show goes in `<!-- bbcode: ... -->`, and text it should leave
  out between `<!-- bbcode-skip -->` and `<!-- /bbcode-skip -->`.
- At release time, turn `docs/UNRELEASED.md` into the new `changelog.txt` entry
  (newest first), empty its list, and update affected docs for user-facing changes. Keep `## Version`, `## AddOnVersion`, the top `changelog.txt` version,
  and the release tag (`v<version>`) in sync; the audit checks the first three
  and the release workflow rejects a mismatched tag.
- `changelog.txt` is also the ESOUI changelog, uploaded in full on every release.
  Keep it a running log: `major.minor.patch - mm/dd/yyyy` followed by `- ` bullets,
  newest entry at the top, with no header text above it.
- ESOUI's `compatible` field takes the game version (`12.1.0`), not
  `## APIVersion` (`101051`). Bump `## APIVersion` and add the pair to
  `COMPATIBLE_VERSIONS` in `_tools/esoui_compat.py` on every game update; the
  release workflow fails when the pair is missing or not offered by ESOUI.

## ESOUI rules

ESOUI asks every upload to follow "rules & best practice"
(<https://www.esoui.com/forums/showthread.php?t=10790>). A moderator (Baertram)
reviewed this add-on against it and reported leaking globals and other problems.
`docs/ESOUI_RULES.md` records that review: what is compliant, each gap, and each
decision with its reason. Keep it current when a rule or a decision changes.
`_tools/esoui_rules.py` checks the parts a script can check. Its errors fail the
audit, so CI and the release workflow enforce them. Its warnings are best
practices, shown in the factory gates for reviewers.

- **One global table.** Everything shared is a field of `KelaPadUI`
  (`lua_names.py`); see "Working method".
- **Manifest.**
  - Every `DependsOn` carries `>=<AddOnVersion>` of the version tested against.
  - `## APIVersion` lists one or two values.
  - Saved variables are named after the add-on (`KelaPadUIEnhanced_SV`). A legacy
    name stays only in `LEGACY_SAVED_VARIABLES` with its reason.
- **Description (`README.md`).**
  - The AI disclosure comes first, then a `Requires:` line naming every
    `DependsOn`.
  - The Credits name every add-on, author and site that code, data, ids or a
    method came from, with its licence when it has one (UESP is CC BY-SA 2.5).
  - Add the source to `CREDITED_SOURCES` in `esoui_rules.py` in the same change
    that starts using it, and say where it came from in a comment next to the
    code.
- **Chat.**
  - No "loaded" message and no unprompted chat output: diagnostics go to
    LibDebugLogger.
  - Chat output is allowed only where the player asked for it (a slash command)
    or a setting turns it on. Each such file is listed in `CHAT_OUTPUT_ALLOWED`
    with its reason.
  - Never send chat for the player. Pre-filling the chat box
    (`CHAT_SYSTEM:StartTextEntry`) is fine; the player still presses Enter.
- **Event filters.**
  - Register high-frequency events (`EVENT_COMBAT_EVENT`, `EVENT_EFFECT_CHANGED`,
    `EVENT_INVENTORY_SINGLE_SLOT_UPDATE`, `EVENT_POWER_UPDATE`) with
    `AddFilterForEvent`, all filters in one call per namespace.
  - A filter takes one value, so one registration per bag or result.
  - `EVENT_INTERFACE_SETTING_CHANGED` also takes a filter (the setting type).
    A callback with a bag filter does not compare the bag id again.
  - One callback is never registered both with and without a filter: filter
    every registration (the lock events take `REGISTER_FILTER_BAG_ID` too) or
    give each event its own callback that calls the shared part (audit
    `filtered_events`).
- **Slash commands.** Register `SLASH_COMMANDS` entries inside a function that
  `KelaPadUI_OnLoaded` calls (`KelaPadUI.RegisterPledgeCommands`), never when a
  file loads (audit `slash`).
- **Local alias.** Every file that uses `KelaPadUI.` starts with
  `local KelaPadUI = KelaPadUI` (audit `local_alias`).
- **Existence tests.** Never assume; check it exists and test only what can
  really be missing. Verify a name in the game source and `ESOUIDocumentation.txt`,
  or in game with `/script d(NAME)` (open the scene first: the game creates many
  objects on first use). A test on an API function or constant from the docs, on
  a global the base game defines at the top level of its UI (`if SCENE_MANAGER
  then`, `X and X(...)`, `type(X) == "function"`, `not X`), or on a name nothing
  defines is dead code, and the moderator lists each one (audits `base_guards`,
  `guards`). So is a test on an object whose constructor the base game calls at
  file scope (`COMPANION_SKILLS_DATA_MANAGER`), or on a screen or scene in
  `CONFIRMED_AT_LOAD` (checked in game). Guards stay on optional add-ons and
  libraries, on objects not confirmed yet, and on fields set on first use. A ZO_/SI_
  name or font the base game does not contain is a typo (audits `unknown_names`,
  `fonts`); a deliberate probe, or an add-on that is not installed here, is
  listed in `UNVERIFIED_GLOBAL_REASONS` with its reason. If you cannot verify a
  name, ask the author to check it in game instead of adding a guard.
- **`pcall`.** Wrap a call only when it can really raise in normal play (a
  saved id passed to a game call, another add-on's function). A missing add-on
  is a nil check, not a `pcall`. Log or return the failure, never swallow it,
  and keep the wrapped call small. Every file with a `pcall` has a reason in
  `PCALL_REASONS` in `_tools/esoui_rules.py` (audit `pcall`).
- **Textures.** DDS files are DXT5 or DXT3; a DXT1 file needs a listed reason
  (audit `dds`).
- **Saved variables.** `NewAccountWide` data is shared across NA, EU and PTS;
  each account-wide saved variable is listed in `ACCOUNT_WIDE_SAVED_VARS`
  with why (audit `saved`).
- **Hooks.**
  - Hook a class, not the object, when the class is global in the base game
    (`ZO_GamepadTradingHouse_CreateListing`, not
    `TRADING_HOUSE_CREATE_LISTING_GAMEPAD`). An object hook hides later class
    hooks by other add-ons.
  - Objects of file-local classes can only be hooked on the object.
- **No LibStub, no bundled libraries.** Every library is its own add-on in
  `DependsOn` or `OptionalDependsOn`.
- **Polling.** No polling where an event or a callback will do. The dashboard's
  one-second check is the documented exception: a callback in the main menu's
  hide path tainted Tamriel Tomes. The other one is the trait research page's
  15-second timer: no event fires when a research timer runs out, so the page
  re-reads the countdowns and rebuilds when one has passed; it exists only while
  the page is showing (registered on `SCENE_SHOWING`, removed on `SCENE_HIDING`).
- **Before a release,** run `python _tools/esoui_rules.py --report` and read the
  warnings. The report has the same shape as the moderator's: findings, then
  the globals each file creates.
- **An ESOUI moderator's or user's report** (globals, rules, credits) goes into
  `docs/ESOUI_RULES.md` as a gap with a plan. Make it a check in
  `esoui_rules.py` when a script can find it, so it cannot come back. His
  review is an automated scan of the release zip (global functions, XSD
  errors, unknown globals, slash commands, saved variables, DDS format, the
  local alias, `pcall`, existence tests, event filters). A finding that is a
  false positive is recorded in `docs/ESOUI_RULES.md` with its evidence; he
  asks for those by private message.

## Agent factory

Routine work has repo skills that run multi-agent workflows: `/kpui-bugfix`,
`/kpui-feature`, `/kpui-triage`, and `/kpui-compat` (see `.claude/factory/README.md`).
They start only by hand, never commit, push or post, and end with an in-game test
checklist. Their checks are scripts any agent can run directly:

- `python _tools/lua_names.py` - undefined names and stray globals in changed Lua
  files (`--all` for every file; known findings in older code live in
  `_tools/lua_names_baseline.json`).
- `python _tools/l10n_review.py` - changed strings beside each translation, flagged.
- `python _tools/game_terms.py "<term>"` - the game's own wording in every language.
- `python _tools/compat_scan.py all` - base-game, dependency and add-on conflict checks.
- `python _tools/sv_inspect.py` - what Fight Stats saved, one line per fight
  (`--log <n>` writes that fight's full fight log as CSV).
- `python _tools/esoui_rules.py` - ESOUI's add-on rules and best practices
  (`--report` for a Markdown report like a moderator's).
- `python _tools/factory_gates.py <run folder>` - a run's changed files from git, plus
  the audit, lua_names and the ESOUI rules, as JSON.

## Read next

- `docs/DEVELOPMENT_NOTES.md` - conventions, pitfalls, and the "never do this"
  list.
- `docs/MAINTENANCE.md` - architecture, validation workflow, and in-game checks.
- `docs/SETTINGS.md` - setting IDs and the add-a-setting procedure.
- `docs/TRADING_HOUSE.md` - trading modules and test notes.
- `docs/RELEASING.md` - packaging, GitHub Actions, and the ESOUI upload API.
- `docs/ESOUI_RULES.md` - the ESOUI rules review, its gaps and decisions.
- `docs/FEEDBACK.md` - the ESOUI comment to GitHub issue pipeline and its tags.
- `TODO.md` - open work and rated candidates.
