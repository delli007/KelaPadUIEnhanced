# KelaPadUI Enhanced Development Notes

This is the quick reference for future updates, additions, and fixes. Use it
with `docs/MAINTENANCE.md` and `TODO.md`.

## Current architecture

- Target API: `101051`.
- Startup is eager. Do not reintroduce lazy loading for sets or trading history.
- `LibSets` is required (`0.9.4`, API `101051`/`101052`).
- TTC and ATT are independent optional providers. The add-on must work with
  TTC-only, ATT-only, both, and neither.
- Multi-file features live in subfolders of `kpui_features/`: `antiquities/`,
  `companion/`, `crafting/`, `dungeon_finder/`, `filters/`, `hud/`, `journals/`
  (Fight Stats in `fightstats/`), `mainmenu/`, `sets/`, and `tradinghouse/`.
  Single-file features, including Trait Research, stay at the feature root.
  Base-game workarounds live in `kpui_features/fixes/` and are gated from the
  Fixes and Patches panel (`7600`).
- Trading-house code lives under `kpui_features/tradinghouse/`:
  - `kpui_tradinghouse_shared.lua`
  - `kpui_tradinghouse_hooks.lua`
  - `kpui_tradinghouse_tooltips.lua`
  - `kpui_tradinghouse_data.lua`
  - `kpui_tradinghouse_controls.lua`
  - `kpui_tradinghouse_gamepad.xml`
  - `kpui_trading_history.lua`
- Static trial and companion data lives in `kpui_data/kpui_data.lua`; keep
  large data tables out of feature modules. Companion rapport sources are rows
  `{ amount, action, cooldown }`: the action is the number of a
  `KELA_COMPANION_ACT<n>` string in `en.lua` (translated like any string; the prefix is in
  `DYNAMIC_STRING_PREFIXES`) and the cooldown is `"none"`, `"unknown"`, `"daily"`, `"once"`,
  seconds, or a table (see the comment above `KelaPadUI.CompanionData`). The source is UESP
  (Online:Companions, CC BY-SA 2.5). The tooltip builds the table from sections styled
  `kelaRapport*` (`kpui_tooltip_styles.lua`); cooldowns of 20 hours or more read Daily.
- Undaunted pledge quests are matched by quest id: `KelaPadUI.PledgeQuestZones` maps each pledge
  quest id to its dungeon zone id, the id the dungeon finder rows carry. Never match quest or
  dungeon names; they differ between languages and data sources.
- Lines written to system chat start with the colored `[KPUI]` prefix
  (`KelaPadUI.Const.ChatLine`).
- Keep the manifest order. Trading-house modules load before
  `kpui_features/kpui_info_tooltip.lua`.

## UI construction

Build UI in Lua. The seven XML files are frozen legacy, listed in the audit's
`XML_ALLOWLIST`; the audit fails on any XML file outside it. The reasons:

- XML is parsed before add-on Lua and always loads, so a reload-gated feature
  still creates its controls and global names while disabled.
- An XML error surfaces as a client log line, not a Lua error, so it is
  invisible on a gamepad UI and cannot be caught by the static audit beyond
  well-formedness.
- Control and virtual-template names share one namespace with every installed
  add-on, so each XML name is a collision risk.

Create screens from a `KelaPadUI.Setup*()` function instead:

```lua
local pane = WINDOW_MANAGER:CreateControl("KelaThingPane", parent, CT_CONTROL)
local label = WINDOW_MANAGER:CreateControl("KelaThingLabel", pane, CT_LABEL)
KelaPadUI.ApplyTextStyle(label, KelaPadUI.Const.TextStyles.Body)
label:SetAnchor(TOPLEFT, pane, TOPLEFT, 0, 0)
```

Use `CreateControlFromVirtual` for core templates (for example
`ZO_VerticalParametricScrollListTemplate`, `ZO_ScrollContainer_Gamepad`) and
`ZO_ObjectPool` for reusable rows. The trait-research page is the reference
for a screen with no XML: it builds its panes from base-game virtual templates.

A new reusable virtual template is the only allowed XML addition. Put it in
`kpui_core/kpui_templates.xml`, give it a globally unique name, and keep it
minimal — no colors or layout that Lua can set.

## Text styling

`KelaPadUI.Const.TextStyles` in `kpui_core/kpui_constants.lua` is the single source of
truth for how KelaPadUI Enhanced text looks. Pick a style instead of hardcoding a font or
a colour:

| Style | Look | Use for |
| --- | --- | --- |
| `Title` | large, white | screen and page titles |
| `SectionTitle` | bold, gold | section titles such as WEAPONS / ARMOR / JEWELRY |
| `ListHeader` | bold, uppercase, interface-normal colour, left-aligned | headers inside a list, such as CHARACTERS — matches the game's own list headers |
| `CharacterName` | condensed 42px, white | the selected character's name on the trait research page |
| `Body` | 20px, white | normal text and group headings |
| `BodyLarge` | 27px, white | trait names and group headings |
| `Dim` | 20px, off-white | secondary text |
| `ValuePositive` / `ValueWarning` / `ValueNegative` / `ValueTimer` | light green / light orange / light red / gold | complete, nearly full, full, and running timers |

Apply a style with `KelaPadUI.ApplyTextStyle(label, style)` for a plain label, or
`KelaPadUI.ApplyEntryTextStyle(entryData, style)` for a gamepad list row. Row colours
live on the entry data, because the core row setup re-applies them on every
refresh; calling `SetColor` straight on a row label is overwritten.

Coloured runs inside a longer string (a green count, a gold timer) use the same
styles through `ZO_ColorDef:Colorize`.

## Do not regress these

- Keep the five tooltip types:
  `KPUI_GAMEPAD_RIGHT_TOOLTIP`, `KPUI_GAMEPAD_TRADING_TOOLTIP`,
  `KPUI_GAMEPAD_COMPARE_TOOLTIP`, `KPUI_GAMEPAD_COMPARE_TOOLTIP2`, and
  `KPUI_GAMEPAD_LEFT_DIALOG_TOOLTIP`.
- Keep the `QUAD1*` styles and `KelaPadUI.GetStyleHeaderLine`.
- Keep the `ZO_CRAFTING_TOOLTIP_STYLES` copy; core reads that table directly.
- Keep the `SafeAddString` override for `SI_ITEM_FORMAT_STR_SET_NAME`; do not
  assign to the `SI_*` constant directly.
- Keep the flattened settings list and the KELAPADUI main-menu entry. The menu
  entry sits directly below Options and is inserted without renumbering the
  existing entries; settings use the separate KelaPadUI Enhanced submenu.
- Setting IDs are allocated from the blocks in `docs/SETTINGS.md`; the audit
  rejects duplicates, out-of-block IDs, orphaned IDs, and IDs listed in
  `KELA_RETIRED_SETTING_IDS`. Never reuse a shipped ID.
- Guild-specific-store purchases are not added to Kela buying history. Core item
  data has no `itemUniqueId` for those purchases.
- `LibItemLink` is optional. Guard `LIB_ITEM_LINK`; other-quality rows are
  skipped when it is absent. The rows are built only when setting `7511` is on.
- Do not re-add `KELA_RESEARCH_COMPAT`, the dead trait-tooltip replacement
  block, `getTraitHeaderLine`, or `kelaGetSameTraitCount`; the audit lists them
  as removed references.

## Companion snapshot notes

- `kpui_features/companion/kpui_companion.lua` handles the companion menu and rapport
  notifications. `kpui_features/companion/kpui_companion_collections.lua` post-hooks
  `GAMEPAD_COLLECTIONS_BOOK.RefreshStandardTooltip` to add the extra Collections
  tooltip rows. `ZO_GamepadCollectionsBook` is file-local, so the global
  singleton must be hooked.
- Level, XP, slotted skills, ultimate, equipped gear, and the passive perk are
  account-wide, but the game only exposes them for the summoned companion.
  Rapport is per character and is also active-only.
- Store builds in the current server's `companionSnapshots.builds[companionId]` and rapport in
  `companionSnapshots.rapport[characterId][companionId]` (`KelaPadUI.GetServerSavedTable`). Store
  ability ids, never names: names follow the client language and are looked up when drawn.
- Merge only sections that are ready. Never write an empty skills or gear table
  over a good snapshot, and never fabricate missing values. Rows read from a
  cache are labeled as recorded while summoned.
- Read normal skill slots up to `ACTION_BAR_ULTIMATE_SLOT_INDEX`; the ultimate is
  `ACTION_BAR_ULTIMATE_SLOT_INDEX + 1`, and each captured skill also stores a
  1-based `index`. Companion gear uses `BAG_COMPANION_WORN`; skip
  `EQUIP_SLOT_COSTUME`, and skip the off-hand when the main hand is two-handed.
- Skills and the ultimate are captured but not rendered. The tooltip shows the
  perk and description, level/XP, rapport progress and tier, and gear with
  weight and trait.
- Use the `companionCollectionsSection` tooltip style; it matches the Collections
  body text (27px light font, off-white) and uses `bodyHeader` for titles.

## Trading-house notes

- TTC-only uses the core active-guild dialog. ATT-only graph and guild-stat
  sections are skipped when ATT is absent.
- The custom `KPUI_*` tooltip controls are retained intentionally. The copied
  buy/sell/remove confirmation dialogs remain because their C API callbacks
  cannot be hooked for history updates.
- Reset custom crafting-station tooltips from the scene that is actually
  embedded: provisioner recipe mode uses
  `GAMEPAD_PROVISIONER_CREATION_SCENE`, not the root scene, and smithing
  creation uses `GAMEPAD_SMITHING_CREATION_SCENE`. Treat
  `RefreshRecipeDetails(nil)` as teardown and do not re-anchor controls on that
  path.
- Clear cached guild-row arrays after hiding rows before rebuilding them; do not
  append the same controls on every tooltip refresh.
- Other core overrides should be replaced only where a supported hook exists.
- Open trading-house items are listed in `TODO.md`.

## Localization

- `kpui_lang/en.lua` is the only hand-edited locale file and the source of
  truth. Add new user-facing strings there first, in English, with a `KELA_*`
  ID.
- The manifest loads `kpui_lang/en.lua`, then `kpui_lang/$(language).lua`.
  English clients load `en.lua` twice; other clients override the English text
  with `SafeAddString(KELA_ID, "...", 0)`.
- Regenerate the shipped translations from `en.lua` when a commit is requested (not before):

  ```powershell
  python _tools\translate_kpui_lang.py --all
  ```

  `--all` covers de, fr, ru, jp, es, and zh. The script uses the ESO client's own
  localized strings when the English text matches exactly, hand-pinned text from
  its `OVERRIDES` table, and the free Google NMT endpoint for everything else.
  Pass `--offline` to use argostranslate instead, or `--check` to validate the
  existing files without translating. Files use ESO client codes (`jp.lua`);
  `BACKEND_CODES` maps them to the translation service's codes (`ja`).
- Adding a language: add its client code to `SUPPORTED` and `CAMPAIGN` in the
  script (and to `BACKEND_CODES` when the service code differs), add the file to
  `LOCALE_FILES` in `_tools/audit_addon.py`, generate it, then read the result
  and pin game terms in `OVERRIDES` using the client's own wording from
  `esoui-sourcecode/esoui/lang/<code>_client.lua`.
- The generator validates `<<1>>`, `<<1[$d item/$d items]>>`, `%s`/`%d`, and
  newline counts. A string that changes those is retried and then left in
  English, so a regeneration is safe to run unattended.
- Do not hand-edit the generated locale files (`de`, `fr`, `ru`, `jp`, `es`, `zh`); change `en.lua` and
  regenerate. Keep the translation cache
  (`_tools/.translation_cache.json`) out of commits.

## Standard change workflow

1. Read this file, `docs/MAINTENANCE.md`, and the relevant section of `TODO.md`.
2. Search for existing patterns before adding a new helper, setting, string, or
   tooltip style.
3. Keep the change focused. Do not mix cleanup, behavior changes, and
   main-menu color changes in one commit.
4. While a version is in development, note each user-facing change as one bullet
   in `docs/UNRELEASED.md`; `changelog.txt`, the version fields, and the release
   docs change at release time (see AGENTS.md, "Release chores wait for the
   release"). At release, keep the newest `major.minor.patch` changelog version,
   `## Version`, and `## AddOnVersion` (`major*10000 + minor*100 + patch`) in
   sync; the audit checks all three. `changelog.txt` is also the ESOUI changelog:
   a running log (`major.minor.patch - mm/dd/yyyy` plus `- ` bullets, newest
   first) with no header text above the newest entry.
5. Add deferred or risky work to `TODO.md`; do not leave untracked
   `TODO`/`FIXME` markers in Lua/XML.
6. Run the static audit:

   ```powershell
   python _tools\audit_addon.py
   ```

7. Perform the relevant in-game checks before considering the change complete.

## Never do this

### Do not pass a bare quoted `KELA_*` name to `GetString`

`GetString`'s first argument is a string *variable prefix*, not a string id, and
its optional second argument is a context id appended to that prefix:

```lua
GetString(KELA_SETTINGS_SETS_ENABLED)                 -- works: numeric constant
GetString("KELA_SETSSOURCE", sourceIndex)             -- works: resolves KELA_SETSSOURCE<index>
GetString("KELA_TRAIT_RESEARCH_TITLE")                -- BROKEN: returns nothing
```

The game uses the same convention: it defines `SI_ITEMTRAITTYPE0`,
`SI_ITEMTRAITTYPE1`, `SI_ITEMTRAITTYPE10`, ... and calls
`GetString("SI_ITEMTRAITTYPE", traitType)`.

A broken lookup renders as *nothing at all*, which looks exactly like a missing
font or a wrong colour. When a label is blank:

1. grep for `GetString\("KELA_` and fix the call before touching any styling;
2. only then consider the font, the colour, or the control's size.

The audit rejects `GetString("KELA_FOO")` with no context argument; the dynamic
`GetString("KELA_FOO", index)` form is valid and allowed. The pattern stays
easy to miss in review because the two forms look almost identical.

### Do not draw a button texture without the game's texture coords

Some base-game button textures are not full-bleed: the artwork sits in one
corner of a larger canvas. `EsoUI/Art/Buttons/closeButton_up.dds` is a 32x32
texture whose X is drawn in the top-left 20x20, and the game's own close button
crops it:

```xml
<Button name="ZO_CloseButton" ...>
    <Dimensions x="20" y="20"/>
    <TextureCoords left="0" top="0" right="0.625" bottom="0.625"/>
    <Textures normal="EsoUI/Art/Buttons/closeButton_up.dds" .../>
</Button>
```

`20 / 0.625 = 32`, so the crop is the top-left 20x20. Drawn whole into a square
control, the X renders at 62.5% and offset up-left — it looks like a broken
anchor, but it is a texture-coords bug, and no amount of re-anchoring will move
it. When a texture looks consistently off-centre, find the game template that
uses it and copy its `TextureCoords` before touching any anchors.

If one control is reused for several states, reset the other states to the full
texture with `(0, 1, 0, 1)`; a stale crop leaks when the control changes texture.

Watch the argument order: `SetTextureCoords` takes
`(left, right, top, bottom)`, which is *not* the order the XML
`<TextureCoords left top right bottom>` attributes are written in. Passing the
XML order to the call silently produces zero-width or zero-height coordinates,
which renders nothing at all.

### Do not hook protected dialog show functions

Never install `ZO_PreHook`, `ZO_PostHook`, or `SecurePostHook` on
`ZO_Dialogs_ShowDialog`, `ZO_Dialogs_ShowGamepadDialog`,
`ZO_Dialogs_ShowPlatformDialog`, `ZO_Dialogs_ButtonKeybindPressed`, or
`ZO_GamepadTradingHouse_Dialogs_DisplayConfirmationDialog`. The audit fails on
any of these.

Why: ESO decides whether a closure is trusted at *creation* time (compare the
`ZO_Menu` pre-allocation comment in `zo_contextmenus.lua`, which exists only so
those closures are created as secure code). The gamepad dialog button-keybind
descriptors live in a shared pool
(`g_keybindStripDescriptors` in `ZO_GenericDialog_Gamepad.lua`) that is filled
lazily on dialog shows and then reused by every later dialog. If the pool is
grown while add-on code is on the callstack - which is what a hooked
`ZO_Dialogs_ShowDialog` does, because the original call then runs inside an
add-on wrapper - the descriptor's `callback` closure is untrusted for the rest
of the session. Pressing a button on any later core dialog that calls a private
function then fails:

```
Attempt to access a private function 'CancelTaskbarWindowFlash' from insecure code.
The callstack became untrusted 3 stack frame(s) from the top.
```

Instead of hooking:

- decorate dialog data from a `setup` function owned by the dialog table you
  replace or register;
- prefer a KelaPadUI Enhanced scene/fragment over `ZO_Dialogs_ShowGamepadDialog` for
  the add-on's own panels;
- for anything else on a core path, use the `Secure*` hook variants and keep the
  hook out of the callstack that creates controls or closures.

KelaPadUI Enhanced's Quick Access avoids the pool by reusing the gamepad main menu's own
submenu, opened from the Options keybind. Any add-on-shown gamepad dialog that
can appear before a core dialog must either avoid core `buttons` and manage its
own keybind group (passing `KEYBIND_STRIP:GetTopKeybindStateIndex()`), or use an
add-on scene. A reload clears an already-poisoned pool.

`kpui_core/kpui_dialogs.lua` does this for every add-on dialog. Register with
`KelaPadUI.RegisterGamepadDialog(name, info)` instead of
`ZO_Dialogs_RegisterCustomDialog`: it takes the same dialog table, moves its
`buttons` (same shape as core) into an add-on keybind group on the dialog's
keybind state, and removes them when the dialog hides. Use
`KelaPadUI.RefreshGamepadDialogKeybinds(name)` in place of
`ZO_GenericGamepadDialog_RefreshKeybinds`, and
`KelaPadUI.ParametricSelectBackButtons(name)` for the usual Select/Back pair. The
audit fails on `ZO_Dialogs_RegisterCustomDialog` anywhere else. Replacing an
`ESO_Dialogs` entry that the core shows itself is unaffected.

The Quick Access entry is deliberately not in `ZO_MENU_ENTRIES`. The keybind
flags an override, pushes `playerSubmenu`, and replaces the sublist from the
scene's `SCENE_SHOWING` callback (with a `SCENE_SHOWN` check as a safety net).
The main menu also rebuilds the sublist from the selected main-list entry when
inventory, mail, level, or daily-reward updates mark it dirty. A
`SecurePostHook` on `RefreshLists` puts the Quick Access list back afterwards.
ESO has no `SecurePreHook`, so the selected row is tracked by a
`SecurePostHook` on the manager's `OnSelectionChanged` instead of a
before/after snapshot; that hook ignores the selection reports produced by the
core rebuild because the rebuilt rows are not Quick Access rows.
The main menu passes `postPadding = 0` for every entry, which also disables the
list's automatic header padding; set
`postPadding = GAMEPAD_HEADER_DEFAULT_PADDING` on the entry before each section
header or the header overlaps the previous row.

To check a descriptor at runtime, run this with a dialog on screen and look for
`trusted = false`:

```
/script for g in pairs(KEYBIND_STRIP.keybindGroups) do for i=1,#g do local desc=g[i] if type(desc)=="table" and desc.dialog then d(string.format("descriptor callback trusted = %s", tostring(IsTrustedFunction(desc.callback)))) end end end
```

### Do not wrap core functions with the non-secure hooks

`ZO_PreHook`/`ZO_PostHook` build the replacement closure in add-on code, so the
wrapped core function runs inside untrusted code; any private call it makes will
fail. Use `SecurePostHook` for core functions. `ZO_PreHook` and `ZO_PostHook`
stay acceptable for add-on-owned or pure data/UI functions. ESO exposes no
`SecurePreHook`; where a before/after value is needed, hook a separate core
function that reports the value (for example `OnSelectionChanged`) instead.

### Do not iterate saved tables with `#` or `ipairs`, or order UI with `pairs`

Saved data (settings, trading history keyed by id or timestamp) has gaps.
`#t` on such a table returns 0 or an arbitrary boundary, and `ipairs` stops
silently at the first `nil`, so the loop body never runs. Use `pairs` to iterate
and `next(t) ~= nil` to test for emptiness; never use `#t == 0` as an
emptiness check.

`pairs` order is not defined and can differ between clients and sessions. Never
build an ordered list, menu, or saved array directly from it; collect into an
array and `table.sort` with an explicit comparator.

### Do not read player or character state at add-on load

`EVENT_ADD_ON_LOADED` runs before `EVENT_PLAYER_ACTIVATED`. `GetUnitName`,
zone, class, level, and inventory reads at that point can be empty or stale.
Setup at add-on load is intentional here so the gamepad UI exists before the
first frame; keep it, but read character state in `EVENT_PLAYER_ACTIVATED` or
lazily at first use.

### Do not assume saved variables persist immediately

ESO writes `KelaPadUIEnhanced_SV` on `/reloadui` and logout. Code cannot force a
save, and a client crash loses everything since the last write.

- Settings live in the profile-less account bucket (`ZO_SavedVars:NewAccountWide`
  in `kpui_settings_gamepad.lua`), which NA, EU, and PTS share. Anything that
  differs between megaservers goes under the server table (see "Saved data per
  server"); do not add a top-level key for it.
- `KELA_SETTINGS_DEFAULTS` is one shared table. Copy it before storing or
  mutating (`KelaPadUI.GetTableCopy`).
- Stored strings are length-capped by the client (about 2000 characters). Keep
  structured data as nested tables keyed by id, not serialized blobs.

### Do not assume an optional add-on has loaded

`OptionalDependsOn` influences load order but does not guarantee the add-on is
installed, current, or exposes the API you expect. Check the global at each use
(`local junk = PersonalAssistant and PersonalAssistant.Junk`) and never `assert`
on it. This is why TTC, ATT, `LibItemLink`, and PersonalAssistant are guarded per
call even though they are declared.

## Validation matrix

For trading or tooltip changes, check:

- TTC only, ATT only, both providers, and neither provider.
- Trading-house, bank, vendor/store, and crafting-station tooltips.
- Other-quality rows with `LibItemLink` present and absent.
- Buying, listing, and removal history updates.
- The five active tooltip types and their styles.
- Settings screen navigation, defaults, apply/reset behavior, and reload-gated
  feature toggles.

For non-trading changes, at minimum load the add-on and exercise the affected
feature plus the shared tooltip path.

## Documentation map

- `docs/MAINTENANCE.md` - architecture, load order, and validation workflow.
- `docs/SETTINGS.md` - settings storage, IDs, and adding settings.
- `docs/TRADING_HOUSE.md` - trading dependencies, modules, and history data.
- `TODO.md` - open and deferred work.

## Saved data per server

`KelaPadUIEnhanced_SV` is account-wide, so NA, EU and PTS share it. Anything that differs between
servers is kept under `KelaPadUIEnhanced_SV.servers[GetWorldName()]` and read through
`KelaPadUI.GetServerSaved()` (the server's table) or `KelaPadUI.GetServerSavedTable(key, legacyKey)`
(one table of it; `legacyKey` is the old top-level key, and its contents move to the server the
player is on the first time it is asked for). Today that is trade history (`buyingData`,
`listingData`, guilds), companion progress (`companionSnapshots`, rapport included) and the learned
daily reset time of day. Data keyed by character id (trait research, daily trackers, Products lists)
needs no server key, because character ids are unique across the account. Settings, crafting
favorites (`craftFavorites`) and Fight Stats history (`fightStatsHistory`) are meant to be shared.
Do not add a top-level key for something that is server specific.
