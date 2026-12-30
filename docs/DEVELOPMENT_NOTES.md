# Development notes

Details behind the rules in `AGENTS.md`: why the pitfalls exist, how the trickier features work,
and what to check in game.

## Pitfalls

### `GetString` with a quoted name

```lua
GetString(KELA_SETTINGS_SETS_ENABLED)   -- works: numeric constant
GetString("KELA_SETSBOUND", index)      -- works: resolves KELA_SETSBOUND<index>
GetString("KELA_TRAIT_RESEARCH_TITLE")  -- broken: returns nothing
```

A broken lookup draws nothing, which looks like a missing font. When a label is blank, check the
`GetString` call first.

### Dialog show functions and keybind dispatchers

The audit fails on a hook of `ZO_Dialogs_ShowDialog`, `ZO_Dialogs_ShowGamepadDialog`,
`ZO_Dialogs_ShowPlatformDialog`, `ZO_Dialogs_ButtonKeybindPressed`,
`ZO_GamepadTradingHouse_Dialogs_DisplayConfirmationDialog`, `ZO_KeybindStrip_HandleKeybindDown`,
`ZO_KeybindStrip_HandleKeybindUp` and `ZO_KeybindStrip:TryHandlingKeybindDown`.

ESO decides whether a function is trusted when it is created. Gamepad dialog buttons live in a
shared pool that grows as dialogs are shown. If it grows while add-on code is on the call stack,
those buttons stay untrusted until a reload, and a later game dialog fails with:

```
Attempt to access a private function 'CancelTaskbarWindowFlash' from insecure code.
```

A hook on a dispatcher has the same effect on every press that reaches it. Instead:

- register dialogs with `KelaPadUI.RegisterGamepadDialog`, which keeps their buttons out of the
  pool, and refresh them with `KelaPadUI.RefreshGamepadDialogKeybinds`;
- change a dialog's data in its own `setup` function;
- add a keybind group to the scene that owns the input, as `kpui_map_rally.lua` does.

To check for damage, run this with a dialog open and look for `trusted = false`:

```
/script for g in pairs(KEYBIND_STRIP.keybindGroups) do for i=1,#g do local desc=g[i] if type(desc)=="table" and desc.dialog then d(string.format("descriptor callback trusted = %s", tostring(IsTrustedFunction(desc.callback)))) end end end
```

`UpdateDirectionalInput` runs every frame from the engine's input loop, so an add-on version of it
breaks the game's own stick reading. To move focus, call the screen's methods from an event.

### Button textures that are off-center

Some game textures fill only a corner of their canvas (`closeButton_up.dds` uses 20 of 32 pixels).
Copy the `TextureCoords` of the game template that uses the texture. `SetTextureCoords` takes
`(left, right, top, bottom)`, which is not the XML order. Reset to `(0, 1, 0, 1)` when a control is
reused.

### Saved variables

ESO writes them on `/reloadui` and logout only, and cuts strings at about 2000 characters.
Settings are shared by NA, EU and PTS.

Data that differs between servers lives in `KelaPadUIEnhanced_SV.servers[GetWorldName()]`, read
with `KelaPadUI.GetServerSaved()` or `KelaPadUI.GetServerSavedTable(key, legacyKey)` (`legacyKey`
is an old top-level key to move over): trading history, companion progress, Group Finder watches
and the learned daily reset time. Data keyed by character id needs no server key. Settings,
crafting favorites and Fight Stats history are shared on purpose.

### Other add-ons and libraries

- `LibSets.GetDungeonZoneData(zoneId)` returns nothing in LibSets 9040. Read
  `LibSets.GetAllDungeonZoneIdData()[zoneId]`.
- LibSets 9040 gives wrong answers from `IsWeaponSet` (true for every jewelry set) and
  `GetSetEquipTypes` (reads the weapon table). Use `LibSets.IsEquipTypeSet(setId, equipType)`. It is
  also much cheaper than `GetSetItemId` with a filter, which builds a link per item.
- Loot Log, Collectibles Tracker and Raidificator have no API, so their screens read each add-on's
  own tables. Check every type and only read; hiding a collectible is the one write, as in its own
  window.
- Do not use LibExtendedJournal: it has no data API and clears its internal table after loading.
- Load order is neither alphabetical nor controllable. Read the real order in
  `SavedVariables\LibDebugLogger.lua`.

## Text and tooltip styles

Pick a style from `KelaPadUI.Const.TextStyles` (`kpui_core/kpui_constants.lua`) instead of a font or
color, and apply it with `KelaPadUI.ApplyTextStyle(label, style)`. For a list row, set the colors on
its entry data (`SetNameColors`), because the game re-applies row colors on every refresh.

`kpui_core/kpui_tooltip_styles.lua` changes only what differs from the game's `ZO_TOOLTIP_STYLES`
(`KelaOverrideTooltipStyle`). After a game update, compare it with the game's `tooltipstyles.lua`.

## How features work

### Quick Access

It reuses the main menu's own submenu, so it needs no dialog. The Options keybind sets a flag and
pushes `playerSubmenu`, and the list is replaced when that scene shows. The main menu rebuilds the
list when inventory, mail, level or daily rewards change, so a post-hook on `RefreshLists` puts the
Quick Access rows back, and one on `OnSelectionChanged` remembers the selected row. Entries before a
section header need `postPadding = GAMEPAD_HEADER_DEFAULT_PADDING`.

### Pledges and rapport

Pledges are matched by quest id (`KelaPadUI.PledgeQuestZones`), never by name, because names differ
between languages. Rapport sources are rows of `{ amount, action, cooldown }` in
`kpui_data/kpui_data.lua`; the comment above `KelaPadUI.CompanionData` explains them.

### Companion details

The game only exposes level, skills, gear and rapport for the summoned companion, so
`kpui_companion_collections.lua` saves a snapshot and shows it in the Collections tooltip, labeled
as recorded. Save only the sections that are ready, never an empty table over a good one, and store
ability ids, not names. Builds are per account and rapport is per character. Skills are saved but
not shown.

### PersonalAssistant

The banking rule dialog writes `PersonalAssistant.Banking.SavedVars.Custom.PAItemIds` in the shape
PA's own window uses (`operator` is the comparison plus five per bag, in `PAC.OPERATOR` order) and
deletes through `CustomDialogs.deletePABCustomRule`.

### Group menu fix (`kpui_group_menu_fix.lua`)

A group or pet event can rebuild the closed group menu, because the menu counts as open until its
fade ends and other add-ons call `UpdateMenuList()` directly. The rebuild then attaches the Current
Group panel to whatever screen is open and clears that screen's tooltip. The module skips
`UpdateMenuList` while `GAMEPAD_GROUP_SCENE` is not showing and detaches anything left over when it
hides. Never hide the menu's control while the scene is showing: the menu would stay open but
invisible.

### U51 battleground fixes (`kpui_basegame_fixes.lua`)

L2/R2 round paging, scoreboard row sizes, and an Activity Finder entry that unlocks on time. These
mirror fixes ZOS is preparing for 12.2.0. When they are live, delete the module, its manifest line
and setting `7413` (retire the id). The scoreboard part switches itself off when
`ZO_BATTLEGROUND_SCOREBOARD_PLAYER_SMALL_ROW_HEIGHT_GAMEPAD` exists.

### Fight Stats

- **Where it records:** only in PvE and battlegrounds. LibCombat tracks combat while anything is
  registered with it, so every callback is registered there and unregistered elsewhere. Cyrodiil,
  Imperial City, Vengeance and Jerall Pass stay out without a setting and a performance check.
- **Sources:** LibCombat's public fight summary and events. Never use `CMX.lastfights` or
  `fight:CalculateFight`, and never read or write Combat Metrics' settings. Copy what is needed out
  of the fight object and drop it. Callbacks only add to counters.
- **Other members' damage:** the game names the source of a hit only when you are attacker or
  target. The group's total per enemy comes from LibCombat's units (`groupDamageOut`, kept on by a
  `GROUPRECAP` listener), and each member's DPS and HPS from LibGroupCombatStats. Damage members
  take comes from `EVENT_COMBAT_EVENT`, matched by unit id. Do not add a unit-type filter there:
  hits on other members carry no unit type.
- **Debuffs** come from `EFFECTS_OUT` and `GROUPEFFECTS_OUT`; an effect is up while any of its slots
  is.
- **Synergies** are counted from their cooldown effects, because LibCombat never fires
  `LIBCOMBAT_EVENT_SYNERGY`.
- **Death recaps** can arrive after the fight ends and are then added to the fight that just ended.
- **Full fight log** (setting `7422`, off by default): text chunks of at most 1000 bytes, 8 MB per
  fight, kept for the 3 newest fights. Log nothing when it is off.
- **Known effects** are data in `kpui_data/kpui_fight_effects.lua`. Add an ability id only when it is
  proven; otherwise use the English name and icon file name. Weapon and spell versions of one buff
  are one entry.

### Seasonal event dates

The event pins on the maps decide whether an event is running.
`kpui_data/kpui_event_schedule.lua` only adds the time left.

- `.github/workflows/event-dates.yml` runs `_tools/event_schedule.py` daily. It commits dates to
  `master` only when every news post agrees; anything else opens an issue labelled `event-dates`
  with a line to paste. Run `git pull` before working.
- To set a date by hand, start the line's comment with `manual`, and the job leaves it alone.
- Mini-events such as the Night Market are left out: they have no event merchants, so the dates
  could be shown for the wrong event.
- Players get new dates with an update, or with the `DownloadEventDates` scripts from GitHub. Every
  installed version downloads the same file, so add fields but never rename or remove one.

## Adding a language

Add its client code (`jp`, not `ja`) to `SUPPORTED` and `CAMPAIGN` in
`_tools/translate_kpui_lang.py`, to `BACKEND_CODES` when the translation service uses another code,
and to `LOCALE_FILES` in `_tools/audit_addon.py`. Generate the file, read it, and pin game terms in
`OVERRIDES`. The script uses the game's own translations first, then `OVERRIDES`, then Google
Translate (`--offline` uses argostranslate).

## Diagnostics and profiling

- Gamepad chat cannot be copied, so log through `KelaPadUI.LogMessage` (LibDebugLogger; silent when it is not
  installed). `/debuglogger level debug` turns on debug lines.
- `/keladiag` logs settings, daily tracking, dungeon data and recent errors. Enable
  `kpui_core/kpui_diag.lua` in the manifest first.
- ESO has no per-add-on CPU time. Wrap a suspect function at runtime and log slow calls;
  `/reloadui` removes the wrapper:

  ```lua
  /script local f=KelaPadUI.TooltipLayouts.LayoutTradingTooltip; KelaPadUI.TooltipLayouts.LayoutTradingTooltip=function(self,...) local t=GetFrameTimeMilliseconds(); local r=f(self,...); local e=GetFrameTimeMilliseconds()-t; if e>=2 then d(string.format("Kela trading tooltip: %d ms",e)) end; return r end
  ```

- `python _tools\audit_addon.py` needs a Lua 5.3 program: `LUA53` in the environment, the one in
  `ArkadiusTradeTools\ArkadiusTradeToolsExports`, or `lua5.3` on `PATH`. To parse one file:
  `npx.cmd --yes luaparse path\to\file.lua`.

## In-game checks

Run `/reloadui` first, and check only the areas a change touches. Trading has its own list in
`docs/TRADING_HOUSE.md`, settings in `docs/SETTINGS.md`.

- **Main menu:** the KELAPADUI entry sits below Options. Every Quick Access shortcut opens and
  returns correctly, and its list keeps its position through a mail or inventory update.
- **Dashboard:** skill points after a fresh login and after `/reloadui`, with and without USPF.
- **Trait Research:** with and without LibCharacterKnowledge; start, cancel and finish research with
  the page open; the right stick scrolls.
- **Loot Log, Collectibles Tracker, Raidificator:** the entry hides without its add-on; paging, every
  filter, every column's sort; new loot appears while the log is open.
- **Fight Stats:** a dummy fight, a group fight and a battleground (one entry per match). Compare
  with Combat Metrics; check every page and filter, deleting, and that nothing records in Cyrodiil.
  Repeat without LibGroupCombatStats (no Group page) and on a non-English client.
- **Filters** (Antiquities, Achievements, Item Set Collections, reconstruction, recipes): text alone
  and combined, no matches, Clear, Back keeps the choices, and the game's own filters still work.
  Recipe choices survive a reload; achievement choices reset.
- **PersonalAssistant:** add, edit and delete a banking rule, and compare it with PA's own list.
- **Group menu fix:** open and close the group menu, then dismiss a pet with Settings or the bank
  open. Its tooltip stays and no panel appears on the HUD.
- **Account-wide settings,** per category: turn it on with character A and reload (A is unchanged);
  log in to B (B matches A); change one on B and return to A (it arrived); turn it off (B keeps its
  values).
- **Ability Bar,** with the game's timers and back row on and Fancy Action Bar+ off:
  - swap bars: the back row lands in the same place and clear of the health bar;
  - stacks: Molten Whip shows one count per slot, and its timer clears when the stacks are spent;
  - the timer turns red at the warning value; Always show back row follows swaps and empty slots;
  - bar only, numbers only, both, and neither; the count and the countdown never touch;
  - the attribute bar shift and health bar height survive a reload, and a bar moved in Edit HUD
    keeps its place;
  - sliders move the bars live behind the settings screen.
