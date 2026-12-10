# KelaPadUI TODO

This file tracks open and deferred work. Keep it updated after each refactor phase. When an item is completed, call it out in `changelog.txt` and remove it from this list. Rated candidate enhancements and addon integrations live in the section at the end of this file.

## Open work

- Remove the seven frozen legacy XML files by porting their controls to Lua, and
  delete each entry from `XML_ALLOWLIST` in `_tools/audit_addon.py` as it goes.
- Pledge status in the dungeon finder and dashboard matches the English
  "Pledge: " quest-name prefix, so it is blank on DE/FR/RU clients. Match by
  quest or zone ID instead (`kpui_features/dungeon_finder/kpui_dungeon_finder.lua`,
  `kpui_features/mainmenu/kpui_main_menu_dashboard.lua`).
- Fight Stats group damage taken: logged dungeon fights had no `G` lines at all,
  as hits on other members carry no unit type. It now matches the target's unit
  id instead. Record a group dungeon and a battleground with "Record full fight
  log" on, then check that `G` lines appear (`python _tools/sv_inspect.py --log
  <n>`) and match the Group page.


- Account-wide settings: the Gameplay panel is not shared. If it is added,
  leave out its appearance options (hide helm, costume, mount), which are per
  character on purpose (`kpui_features/kpui_account_settings.lua`).

## After the 3.2 release (found by the independent reviews)

Waiting on the user:
- Resource bar base anchor (`kpui_resource_bars.lua`): the game's default anchor is captured once
  at load. Check in game that a bar returns to the same place after the shift setting goes back
  to 0, and after switching between gamepad and keyboard mode.
- Stale group-member unit ids (`kpui_fight_tally.lua`, `memberUnits`): a reused unit id on an enemy
  could count its damage as a member's. The user is logging a group trial (`sv_inspect.py --log`).

Not changed on purpose or not verifiable here:
- Dashboard scroll parenting (`kpui_main_menu_dashboard.lua`): rows hang off the scroll control, not
  its scroll child. Revisit only if scrolling fails when the dashboard overflows.

Release-time work:
- Locale spacing: 14 to 15 strings per language lose leading or trailing spaces, and
  `translate_kpui_lang.py` does not compare edge spaces. Fix the check, correct the strings, pin
  `zh` `KELA_SETS_DIALOG_WTB` ("World Bank", should mean "want to buy"). Two locale-only orphan IDs
  (`KELA_TRADING_TRADING_NOTEFFECTLOTS`, `KELA_TRADING_TRADING_PAGES`) go at the same time.
- First CI run: check that cloning `esoui/esoui` to `~/esoui-sourcecode` and `lua_names.py --all`
  pass on the runner.
- Reply to the ESOUI moderator (BBCode, see the session notes): add that trade history, companion
  progress and the reset time are now per server.
- Release chores from AGENTS.md: translations, `changelog.txt`, `README.md`/`README.bbcode`,
  versions, `python _tools/esoui_rules.py --report`.

Smaller items:
- `listingData.guildsTable` is written at every load and never read.
- English-only text still in code: `kpui_data/kpui_data.lua` CompanionData rows, " in guild " in
  `kpui_tradinghouse_shared.lua`, the sets screen keybind names.
- Replaced tooltip methods differ from the game on purpose (see `REPLACED_BASE_METHODS`): enchant
  suppression styles, and the style line ignores `GetItemLinkShowItemStyleInTooltip`.
- Tooltip dispatcher (`kpui_tooltip_gamepad.lua`): the `__index` returns a layout function for any
  unknown name, so a typo fails silently. List the names.
- `ZO_TOOLTIP_STYLES` is edited in place (`kpui_tooltip_styles.lua`); decide whether to copy it.
- Fight Stats: duplicated damage-mix code with an unguarded division; `kpui_fight_ui.lua:354` and
  `kpui_fight_tally.lua:540` silent fallbacks.
- Products search (`kpui_craft_product_search.lua`): no cap on probes for a very large bag.
- Dungeon info: an early call caches an empty result; the "The" strip is English only.
- Sets screen: dialog callbacks and `dialogDropdowns` grow on every row setup (`kpui_sets_gamepad.lua`
  lines near 838 and 915); `pairs()` order drives some visible text; concatenated phrases.
- Trading history: `RemoveFromListingTable` is O(sales x listings) on login.
- Companion: the live gear read for the active companion should replace a cached snapshot even when
  empty (design decision).
- Remaining LOW items of the deep reviews are in `.factory/review-deep-a.md` and the session notes.

## Candidate enhancements

- Additional price providers: optional Master Merchant, LibPrice or ESO-Hub adapters behind capability checks and source labels.

## Enhancement Notes

New runtime modules must be added to `KelaPadUIEnhanced.txt` and, when gated, initialized from `KelaPadUI.lua`; new settings go in `kpui_core/kpui_settings_gamepad.lua` and `docs/SETTINGS.md`; new user-facing text goes in `kpui_lang/en.lua`; optional libraries go in `OptionalDependsOn` and must be guarded.

Any candidate must preserve the current invariants: TTC and ATT stay independent optional providers; keep the five tooltip types, `QUAD1*` styles and `KelaPadUI.GetStyleHeaderLine`; keep the flattened settings list and the setting-ID blocks in `docs/SETTINGS.md`; keep the KELAPADUI main-menu entry directly below Options without reindexing `ZO_MENU_ENTRIES`; build new UI in Lua and do not add XML files (the legacy XML set is frozen and slated for removal); avoid overwriting or rewriting core base-game elements to prevent issues when the game is updated;

## Already implemented: Do not duplicate

enhanced gamepad item/trading tooltips, set browser, antiquities filters and leads, trading history and TTC/ATT price rows, companion rapport, companion Collections tooltip details (perk and description, level and XP, rapport progress and tier, equipped gear with weight and trait; skills tracked but hidden), dungeon-finder pledges and `/pledges`, chat commands/achievement links/player context menu, gamepad map rally point, main-menu quick shortcuts, the KELAPAD dashboard, PersonalAssistant permanent-junk marking, and the trait research matrix.