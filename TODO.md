# KelaPadUI TODO

Open and deferred work only. When an item is done, call it out in `docs/UNRELEASED.md`
and remove it here.

## Waiting on an in-game check

- Fight Stats group damage taken: logged dungeon fights had no `G` lines, because hits on
  other members carry no unit type. It now matches the target's unit id instead. Record a
  group dungeon and a battleground with "Record full fight log" on, then check that `G`
  lines appear (`python _tools/sv_inspect.py --log <n>`) and match the Group page.
- Stale group-member unit ids (`kpui_fight_tally.lua`, `memberUnits`): a unit id that is
  reused by an enemy could count that enemy's damage as a member's. The same log shows it:
  look for a member's unit id later appearing on an enemy.
- Resource bar base anchor (`kpui_resource_bars.lua`): the game's anchor is captured once.
  Set the shift settings, set them back to 0, and check the bars return to the same place;
  repeat after switching between gamepad and keyboard mode.
- Dashboard scroll parenting (`kpui_main_menu_dashboard.lua`): rows hang off the scroll
  control, not its scroll child. Revisit only if scrolling fails when the dashboard overflows.
- `FancyActionBar` and `ActionDurationReminder` (`kpui_action_bar.lua`): neither add-on is
  installed here, so their global names are unverified. With either installed, run
  `/script d(FancyActionBar)` and fix the name if it prints nil.

## Open work

- Remove the seven frozen legacy XML files by porting their controls to Lua, and delete each
  entry from `XML_ALLOWLIST` in `_tools/audit_addon.py` as it goes.
- Pledge status in the dungeon finder and dashboard matches the English "Pledge: " quest-name
  prefix, so it is blank on DE/FR/RU clients. Match by quest or zone ID instead
  (`kpui_features/dungeon_finder/kpui_dungeon_finder.lua`,
  `kpui_features/mainmenu/kpui_main_menu_dashboard.lua`).

## Smaller items

- `listingData.guildsTable` is written at every load and never read (`kpui_trading_history.lua`).
- English-only text in code: the `CompanionData` rows in `kpui_data/kpui_data.lua`, " in guild "
  in `kpui_tradinghouse_shared.lua`, and the "KPUI Sets" keybind names in
  `kpui_sets_gamepad.lua`.
- The tooltip dispatcher's `__index` (`kpui_tooltip_gamepad.lua`) returns a layout function for
  any unknown name, so a typo fails silently. Check the name against the list of layouts.
- `ZO_TOOLTIP_STYLES` is edited in place (`kpui_tooltip_styles.lua`); decide whether to copy it
  (AGENTS.md: the style copy is `ZO_CRAFTING_TOOLTIP_STYLES`).
- Fight Stats: `AddDamageMix` and `AddDeliverySection` share the same `Line` helper
  (`kpui_fight_ui.lua`).
- Products search (`kpui_craft_product_search.lua`): no cap on the probes for a very large bag.
- Sets screen: dialog callbacks and `dialogDropdowns` grow on every row setup
  (`kpui_sets_gamepad.lua`); some visible text depends on `pairs()` order.
- Trading history: `RemoveFromListingTable` is O(sales x listings) at login.
- Companion: the live gear read for the active companion does not replace a cached snapshot
  when it comes back empty. Decide whether it should.
