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

## Candidate enhancements

- Additional price providers: optional Master Merchant, LibPrice or ESO-Hub adapters behind capability checks and source labels.

## Enhancement Notes

New runtime modules must be added to `KelaPadUIEnhanced.txt` and, when gated, initialized from `KelaPadUI.lua`; new settings go in `kpui_core/kpui_settings_gamepad.lua` and `docs/SETTINGS.md`; new user-facing text goes in `kpui_lang/en.lua`; optional libraries go in `OptionalDependsOn` and must be guarded.

Any candidate must preserve the current invariants: TTC and ATT stay independent optional providers; keep the five tooltip types, `QUAD1*` styles and `KelaPadUI.GetStyleHeaderLine`; keep the flattened settings list and the setting-ID blocks in `docs/SETTINGS.md`; keep the KELAPADUI main-menu entry directly below Options without reindexing `ZO_MENU_ENTRIES`; build new UI in Lua and do not add XML files (the legacy XML set is frozen and slated for removal); avoid overwriting or rewriting core base-game elements to prevent issues when the game is updated;

## Already implemented: Do not duplicate

enhanced gamepad item/trading tooltips, set browser, antiquities filters and leads, trading history and TTC/ATT price rows, companion rapport, companion Collections tooltip details (perk and description, level and XP, rapport progress and tier, equipped gear with weight and trait; skills tracked but hidden), dungeon-finder pledges and `/pledges`, chat commands/achievement links/player context menu, gamepad map rally point, main-menu quick shortcuts, the KELAPAD dashboard, PersonalAssistant permanent-junk marking, and the trait research matrix.