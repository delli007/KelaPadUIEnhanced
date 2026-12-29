# Settings

Where settings are stored, the setting ids, and how to add or retire one.

## Storage

Settings live in `KelaPadUIEnhanced_SV.settingsAccountWide`, as strings, under the add-on's own
system id (`KelaPadUI.Setting.SYSTEM`, 7000). They never reach the game's `GetSetting` or
`SetSetting`. The settings screen changes a working copy and saves it when it closes. Missing values
are filled from `KELA_SETTINGS_DEFAULTS` without touching the player's choices.

```lua
KelaPadUI.GetSettingBool(KelaPadUI.Setting.SYSTEM, KelaPadUI.Setting.PANEL_FEATURES_COMPANION)
KelaPadUI.GetSettingNumber(KelaPadUI.Setting.SYSTEM, KelaPadUI.Setting.PANEL_ACTIONBAR_RAISE)
KelaPadUI.SetSetting(KelaPadUI.Setting.SYSTEM, KelaPadUI.Setting.PANEL_TRADE_ATT_PERIOD, "20", true)  -- true saves now
```

Read the ATT analysis period with `KelaPadUI.GetATTAnalysisPeriod()`, which keeps it within 1-30.

## Setting ids

The constants are fields of `KelaPadUI.Setting`. A toggle needs a reload unless noted.

| Range | Purpose |
| --- | --- |
| `7000` | `SYSTEM` (system id, not a setting) |
| `7001`-`7299` | Reserved buffer; do not allocate |
| `7300`-`7399` | Core panels (Journals and Browsers, Fight Stats) |
| `7400`-`7499` | Feature toggles |
| `7500`-`7599` | Trading house |
| `7600`-`7699` | Fixes and Patches panel |
| `7700`-`7799` | Account-wide game settings panel |
| `7800`-`7899` | Ability Bar panel |
| `7900`-`7999` | Reserve |

Use the lowest free number in the block that owns the feature, and never one that has shipped: list a
removed id in `KELA_RETIRED_SETTING_IDS`, and the audit rejects it from then on. `7405` and `7503`
never shipped and are free once taken out of `KELA_LEGACY_SETTING_IDS`.

### Journals and Browsers

| ID | Constant | Default |
| --- | --- | --- |
| `7304` | `PANEL_JOURNALS` (panel) | - |
| `7301` | `PANEL_SETS_ENABLED` | `true` |
| `7303` | `PANEL_TRAIT_RESEARCH_ENABLED` | `true` |
| `7414` | `PANEL_FEATURES_CHARACTER_KNOWLEDGE` | `true` |
| `7415` | `PANEL_FEATURES_LOOT_LOG` | `true` |
| `7416` | `PANEL_FEATURES_COLLECTIBLES_TRACKER` | `true` |
| `7417` | `PANEL_FEATURES_RAIDIFICATOR` | `true` |

Only the trait research matrix needs a reload. `7300`, `7302` and `7407` are retired.

### Fight Stats

| ID | Constant | Default |
| --- | --- | --- |
| `7305` | `PANEL_FIGHT_STATS` (panel) | - |
| `7418` | `PANEL_FEATURES_FIGHT_STATS` | `true` |
| `7419` | `PANEL_FIGHT_STATS_PVE` | `true` |
| `7423` | `PANEL_FIGHT_STATS_OVERLAND` | `false` |
| `7426` | `PANEL_FIGHT_STATS_ENDLESS` | `true` |
| `7420` | `PANEL_FIGHT_STATS_BATTLEGROUNDS` | `true` |
| `7421` | `PANEL_FIGHT_STATS_KEPT` | `10` (fights, 1-40) |
| `7422` | `PANEL_FIGHT_STATS_LOG` | `false` |

All apply at once (`KELA_FIGHT_STATS_SETTINGS_CHANGED`). `7418` is the master toggle and needs
LibCombat.

- `7419` covers group dungeons, trials, arenas and houses. `7423` covers the open world, delves and
  public dungeons, whose short fights would push the others out of the list. The game calls delves
  and public dungeons dungeons too; only a group dungeon has a difficulty.
- `7426` covers the Infinite Archive, and `7420` battlegrounds, one entry per match.
- `7421` is Fight Stats' own number and has nothing to do with Combat Metrics' `fighthistory`.
- `7422` is the full fight log. Read one with `python _tools/sv_inspect.py --log <n>`; its limits are
  in `docs/DEVELOPMENT_NOTES.md`.

### Features

| ID | Constant | Default |
| --- | --- | --- |
| `7400` | `PANEL_FEATURES` (panel) | - |
| `7401` | `PANEL_FEATURES_COMPANION` | `true` |
| `7424` | `PANEL_FEATURES_COMPANION_RAPPORT_CHAT` | `true` |
| `7402` | `PANEL_FEATURES_DUNGEON_FINDER` | `true` |
| `7403` | `PANEL_FEATURES_CHAT_TOOLS` | `true` |
| `7404` | `PANEL_FEATURES_MAP_RALLY` | `true` |
| `7406` | `PANEL_FEATURES_ANTIQUITY_LEADS` | `true` |
| `7408` | `PANEL_FEATURES_MAIN_MENU_SHORTCUTS` | `true` |
| `7409` | `PANEL_FEATURES_MAIN_MENU_DASHBOARD` | `true` |
| `7410` | `PANEL_FEATURES_PA_JUNK` | `true` |
| `7411` | `PANEL_FEATURES_PS5_BUTTONS` | `false` |
| `7412` | `PANEL_FEATURES_GAMEPAD_FILTERS` | `true` |
| `7425` | `PANEL_FEATURES_CRAFT_FAVORITES` | `true` |
| `7427` | `PANEL_FEATURES_TOME_CLAIM` | `true` |
| `7428` | `PANEL_FEATURES_GROUP_FINDER_NOTIFICATIONS` | `true` |

- `7401` also controls the extra rows in the Collections companion tooltip.
- `7424` (rapport changes in chat) follows `7401`. It and `7411` apply at once.
- `7410` does nothing without PersonalAssistant or with its custom junk rules off.
- `7412` covers the filters for Antiquities, Item Set Collections, reconstruction, recipes and
  achievements.
- `7427` claims a Tome challenge when it can be claimed and once after login, with one chat line per
  claim.
- `7428` searches only while the player watches a category, each at its own interval (10 seconds to
  5 minutes). It pauses while the Group Finder is open, while the player has a listing or an
  application, and in a group unless the player allows it; notifications wait for combat to end. The
  watches are chosen on the Group Finder's Notifications screen and saved per server. The chat link
  opens the game's own results list, and joining is the game's button. Every search puts the player's
  own filters back.

Leaving the settings after changing a toggle that needs a reload offers one. The dialog waits for the
scene change to end, so the reload is not requested from inside it.

### Fixes and patches

| ID | Constant | Default |
| --- | --- | --- |
| `7600` | `PANEL_FIXES` (panel) | - |
| `7601` | `PANEL_FIXES_GROUP_MENU` | `true` |
| `7413` | `PANEL_FIXES_BG_U51` | `true` |

How they work, and when to delete `7413`, is in `docs/DEVELOPMENT_NOTES.md`.

### Account-wide game settings

| ID | Constant | Default |
| --- | --- | --- |
| `7700` | `PANEL_ACCOUNT` (panel) | - |
| `7701` | `PANEL_ACCOUNT_SYNC_COMBAT` | `false` |
| `7702` | `PANEL_ACCOUNT_SYNC_CAMERA` | `false` |
| `7703` | `PANEL_ACCOUNT_SYNC_INTERFACE` | `false` |
| `7704` | `PANEL_ACCOUNT_SYNC_NAMEPLATES` | `false` |
| `7705` | `PANEL_ACCOUNT_SYNC_SOCIAL` | `false` |

Each toggle shares one category of the game's Options across the account, and applies at once. The
last change wins. `kpui_features/kpui_account_settings.lua` is the only code that calls the game's
`GetSetting` and `SetSetting`, and only with the game's own constants.

- **Turning one on** copies this character's values to `KelaPadUIEnhanced_SV.accountGameSettings`.
- **At login,** values that differ are written once, at the first `EVENT_PLAYER_ACTIVATED`. Nothing is
  read back before that, so a new character never overwrites the shared copy.
- **Changes** are read back when the Options close, on `EVENT_INTERFACE_SETTING_CHANGED` (which covers
  Edit HUD) and at logout.
- **Saved keys** are the names of the game's constants, looked up when they are used.

Left out on purpose:

- anything already in the client's `UserSettings.txt`, which every character shares: camera
  inversion, sensitivity, assassination camera, screen shake and siege camera;
- the text language, which needs a reload;
- the keyboard chat's text size and opacity, and restricted communication;
- settings read through `GetSettingOverride`, and the Gameplay appearance options, which are per
  character by design.

To add a category, add it to `CATEGORIES` and `CATEGORY_ORDER` in that module and a
`KelaAccountSyncRow` with the next `77xx` id. The game's settings are in its
`optionspanel_*_shared.lua`.

### Trading Interface

| ID | Constant | Default | Controls |
| --- | --- | --- | --- |
| `7500` | `PANEL_TRADE` (panel) | - | |
| `7501` | `PANEL_TRADE_ENABLED` | `true` | Everything below; needs TTC, ATT or MM. |
| `7502` | `PANEL_TRADE_ATT_PERIOD` | `15` | ATT analysis period in days, 1-30. ATT only. |
| `7504` | `PANEL_TRADE_TOOLTIP_TRADINGHOUSE` | `true` | Guild store tooltips. |
| `7505` | `PANEL_TRADE_TOOLTIP_BANK` | `true` | Bank tooltips. |
| `7506` | `PANEL_TRADE_TOOLTIP_STORE` | `true` | Vendor tooltips. |
| `7507` | `PANEL_TRADE_TOOLTIP_CRAFTING` | `true` | Crafting station tooltips. |
| `7508` | `PANEL_TRADE_TOOLTIP_GUILDSTAT` | `true` | Guild statistics. ATT only. |
| `7509` | `PANEL_TRADE_TOOLTIP_ATTINFO` | `true` | Sales graph and guild sales. ATT only. |
| `7510` | `PANEL_TRADE_TOOLTIP_LISTINGS` | `true` | Your previous listings. |
| `7511` | `PANEL_TRADE_TOOLTIP_QUALITY` | `true` | Prices in other qualities. |
| `7512` | `PANEL_TRADE_TOOLTIP_PRODUCTION` | `true` | What a recipe or raw material makes. |
| `7513` | `PANEL_TRADE_TOOLTIP_COMPONENTS` | `true` | Crafting parts. ATT only. |

Only `7501` needs a reload. The section rows show while at least one tooltip place is on.

### Ability Bar

| ID | Constant | Default |
| --- | --- | --- |
| `7800` | `PANEL_ACTIONBAR` (panel) | - |
| `7801` | `PANEL_ACTIONBAR_ENABLED` | `false` |
| `7802` | `PANEL_ACTIONBAR_STACKS` | `true` |
| `7803` | `PANEL_ACTIONBAR_EXPIRY_WARNING` | `3` (seconds, 0 = off) |
| `7804` | `PANEL_ACTIONBAR_RAISE` | `10` (pixels, 0-40) |
| `7805` | `PANEL_ACTIONBAR_SECONDS` (timer numbers) | `false` |
| `7806` | `PANEL_ACTIONBAR_RESOURCE_SHIFT` | `0` (pixels) |
| `7807` | `PANEL_ACTIONBAR_ALWAYS_SHOW` | `false` |
| `7808` | `PANEL_ACTIONBAR_BAR` (timer progress bar) | `true` |
| `7809` | `PANEL_ACTIONBAR_HEALTH_RAISE` | `0` (pixels, -100 to 200) |
| `7810` | `PANEL_ACTIONBAR_GCD_ENABLED` | `false` |
| `7812` | `PANEL_ACTIONBAR_GCD_ORIENTATION` | `0` (0 = horizontal, 1 = vertical) |
| `7813` | `PANEL_ACTIONBAR_GCD_LENGTH` | `1` (0-3 = small, medium, large, extra large) |
| `7814` | `PANEL_ACTIONBAR_GCD_WEAVE_MS` | `300` (ms; 0 = no light attack colour) |

Only `7801` and `7810` need a reload. `7811` is retired. While the settings are open,
`kpui_hud_preview.lua` shows the bars behind them.

- **`7801`, master toggle:** `kpui_features/hud/kpui_action_bar.lua` adds to the game's bar and does
  not replace it. It stays off with Fancy Action Bar+ or Action Duration Reminder, which replace the
  back row.
- **`7802`, stacks:** from the slot's own effect, or from a buff in `STACK_BUFFS` for a skill that
  spends one (Seething Fury for Molten Whip). Such a skill shows the buff's time through the game's
  timer, which the game clears on swaps, so post-hooks put it back. Updates run at most every 100 ms.
- **`7805` and `7808`, numbers and bar:** independent. Together they share the strip above the front
  button, the countdown on the left and the stacks on the right. Without the bar the back row moves up
  and its groove is trimmed; the game's `ApplyStyle` undoes the trim, so it is applied again.
- **`7807`, always show back row:** the game shows a back slot only while an effect runs; post-hooks
  show it again when it holds a skill. The ultimate is left out.
- **`7806` and `7809`, attribute bars:** independent of `7801` (`kpui_resource_bars.lua`), and applied
  again after the HUD manager resets the bars. A bar moved in Edit HUD keeps its place.
- **`7810`, global cooldown bar:** independent of `7801` (`kpui_gcd_bar.lua`) and shown only in combat.
  The length comes from `GetSlotCooldownInfo`; a longer cast or channel keeps it running until it ends,
  is interrupted, or another skill is used.
- **`7812`-`7814`** are also in Edit HUD, which saves the bar's place itself. Edit HUD names a choice
  with `GetString(prefix, value)`, so the `KELA_GCD_WEAVE<ms>` strings are made at setup.
- **`7814`, light attack window:** a cue the player tunes, because the game has no event for it.

## The settings screen

`kela_options_root` is one list. `KELA_SETTINGS_CATEGORY_ORDER` in
`kpui_core/kpui_settings_gamepad.lua` sets the order of the categories. The first visible setting of
each carries the category's name, so do not give it a header of its own.

## Adding a setting

1. Add the constant, with an id from the feature's block.
2. Add `{ panel, system, settingId }` to `KELA_SETTINGS_DATA[panel]` where it should appear.
3. Add the control to `kela_SettingsData[panel][KelaPadUI.Setting.SYSTEM][settingId]`:

   ```lua
   [KelaPadUI.Setting.PANEL_FEATURES_NEW] =
   {
       controlType = OPTIONS_CHECKBOX,
       system = KelaPadUI.Setting.SYSTEM,
       panel = KelaPadUI.Setting.PANEL_FEATURES,
       settingId = KelaPadUI.Setting.PANEL_FEATURES_NEW,
       text = KELA_SETTINGS_FEATURES_NEW,
       tooltipText = KELA_SETTINGS_FEATURES_NEW_TOOLTIP,
       requiresReload = true,
   },
   ```

4. Add the default to `KELA_SETTINGS_DEFAULTS`, as a string, and the text to `kpui_lang/en.lua`.
5. If it is read once at startup, add the check to `KelaPadUI_OnLoaded()` and set `requiresReload`.
6. Add it to the table above, run the audit, and test it in game.

### Optional fields

- `visible` hides a row and `enabled` greys it out. Each is a boolean or a function.
- `gamepadHasEnabledDependencies = true` refreshes the list when the checkbox changes.
- `requiresText` adds a requirement line to the tooltip.
- `addons` shows the state of other add-ons in the tooltip, from `KELA_ADDONS` (add a new one there
  and to `## OptionalDependsOn` first). Its groups are `required`, `oneOf` (at least one), `optional`,
  and `conflicts` (the feature stays off while one is loaded).
- A slider (`OPTIONS_SLIDER`) needs `minValue` and `maxValue`, and takes `gamepadValueStep` or
  `gamepadValueStepPercent`, `showValue` and `valueFormat`. It has no `events`: name a callback in
  `changedEvent` instead.

## In-game checks

- Every category heading shows, and Settings opens with the Sets browser and Trait Research off.
- Each tooltip shows the right default and whether a reload is needed.
- A slider value, and a value changed just before closing, survive a reload.
- Reset to saved and Reset to defaults work, and show only when there is something to reset.
- Turning a parent toggle off hides or greys out its rows.
