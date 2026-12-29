# KelaPadUI Enhanced Settings

This document covers settings storage, the setting ID blocks and current IDs,
the settings screen, and the steps for adding or retiring a setting.

## Storage model

Settings live in the `settingsAccountWide` table of the `KelaPadUIEnhanced_SV`
saved variable. `kpui_core/kpui_settings_gamepad.lua` keeps three file-local views:

| Local | Role |
| --- | --- |
| `kpuiSVSettingsDefault` | Defaults from `ZO_SavedVars` (`$AccountWide`). |
| `kpuiSVSettingsSaved` | The saved table itself (`settingsAccountWide`). |
| `kpuiSVSettingsCurrent` | Working copy changed by the UI. |

`KelaPadUI.InitializeSettings()` creates the store with version `0.52`, rebuilds
`settingsAccountWide` when its version does not match, and calls
`ApplyMissingSettingDefaults()` on all three views. Missing values are filled from
`KELA_SETTINGS_DEFAULTS` without overwriting user choices.

Changes are held in `kpuiSVSettingsCurrent`. The root settings scene saves them
when it is hidden. The reset dialogs either restore the last saved values or load
the defaults. Do not write the saved-variable table from feature code; use
`KelaPadUI.SetSetting()`.

## Reading and writing

```lua
KelaPadUI.GetSettingBool(KelaPadUI.Setting.SYSTEM, KelaPadUI.Setting.PANEL_FEATURES_COMPANION)
KelaPadUI.GetSettingNumber(KelaPadUI.Setting.SYSTEM, KelaPadUI.Setting.PANEL_TRADE_ATT_PERIOD)
KelaPadUI.SetSetting(KelaPadUI.Setting.SYSTEM, KelaPadUI.Setting.PANEL_TRADE_ATT_PERIOD, "20", true)
```

- `KelaPadUI.GetSettingBool` accepts booleans, `"true"`, `"t"`, `"1"`, `"y"`, and
  numbers greater than zero.
- `KelaPadUI.GetSettingNumber` converts string values with `tonumber`.
- `KelaPadUI.SetSetting` stores strings. The fourth argument saves immediately when true.
- Setting the ATT analysis period calls `KelaPadUI.RequestGuildATTStatUpdate()`.

## Setting ID allocation

`KelaPadUI.Setting.SYSTEM = 7000` is the add-on's private system id. Every setting
ID is stored under it in `settingsAccountWide` and is never passed to the ZOS
`GetSetting`/`SetSetting` API. IDs need to be unique within this add-on and stable
across releases.

| Range | Purpose |
| --- | --- |
| `7000` | `KelaPadUI.Setting.SYSTEM` (system id, not a setting) |
| `7001`-`7299` | Reserved buffer; do not allocate |
| `7300`-`7399` | Core panels (Journals and Browsers, Fight Stats) |
| `7400`-`7499` | Feature toggles |
| `7500`-`7599` | Trading house |
| `7600`-`7699` | Fixes and Patches panel |
| `7700`-`7799` | Account-wide game settings panel |
| `7800`-`7899` | Ability Bar panel |
| `7900`-`7999` | Reserve |

Allocate the lowest free number in the block that owns the feature. Never reuse a
number that has shipped: add a removed ID to `KELA_RETIRED_SETTING_IDS` in
`kpui_core/kpui_settings_gamepad.lua`, and the audit rejects any live setting with
that ID. `KELA_LEGACY_SETTING_IDS` lists IDs removed from saved values at load.
`7405` (Features) and `7503` (Trading) are free; remove a number from
`KELA_LEGACY_SETTING_IDS` before assigning it.

### Journals and Browsers

| ID | Constant | Default |
| --- | --- | --- |
| `7304` | `KelaPadUI.Setting.PANEL_JOURNALS` (panel) | - |
| `7301` | `KelaPadUI.Setting.PANEL_SETS_ENABLED` | `true` |
| `7303` | `KelaPadUI.Setting.PANEL_TRAIT_RESEARCH_ENABLED` | `true` |
| `7414` | `KelaPadUI.Setting.PANEL_FEATURES_CHARACTER_KNOWLEDGE` | `true` |
| `7415` | `KelaPadUI.Setting.PANEL_FEATURES_LOOT_LOG` | `true` |
| `7416` | `KelaPadUI.Setting.PANEL_FEATURES_COLLECTIBLES_TRACKER` | `true` |
| `7417` | `KelaPadUI.Setting.PANEL_FEATURES_RAIDIFICATOR` | `true` |

- One panel for the menu screens: the sets browser, the trait research matrix,
  Character Knowledge, Loot Log, Collectibles Tracker, and Raidificator.
- Each toggle keeps the ID it shipped with, so saved values carry over. Character
  Knowledge (`7414`) is in the Features block but shows on this panel.
- `7300` and `7302` (the old one-row panels) and `7407` (Extended Journal) are retired.
- The trait research matrix is reload-gated. The sets browser, Character Knowledge,
  Loot Log, Collectibles Tracker, and Raidificator check their setting whenever the
  menu is built.

### Fight Stats

| ID | Constant | Default |
| --- | --- | --- |
| `7305` | `KelaPadUI.Setting.PANEL_FIGHT_STATS` (panel) | - |
| `7418` | `KelaPadUI.Setting.PANEL_FEATURES_FIGHT_STATS` | `true` |
| `7419` | `KelaPadUI.Setting.PANEL_FIGHT_STATS_PVE` | `true` |
| `7423` | `KelaPadUI.Setting.PANEL_FIGHT_STATS_OVERLAND` | `false` |
| `7426` | `KelaPadUI.Setting.PANEL_FIGHT_STATS_ENDLESS` | `true` |
| `7420` | `KelaPadUI.Setting.PANEL_FIGHT_STATS_BATTLEGROUNDS` | `true` |
| `7421` | `KelaPadUI.Setting.PANEL_FIGHT_STATS_KEPT` | `10` (fights, 1-40) |
| `7422` | `KelaPadUI.Setting.PANEL_FIGHT_STATS_LOG` | `false` |

- Its own panel, after Journals and Browsers. Its settings keep their Features-block IDs.
- Code lives in `kpui_features/journals/fightstats/` (recording in `kpui_fight_records.lua`).
  - `7418` is the master toggle and needs LibCombat. The rows below it follow it
    (`enabled` is a function) and fire `KELA_FIGHT_STATS_SETTINGS_CHANGED`, so
    changes apply without a reload.
  - `7426` records the Infinite Archive on its own (content `endless`).
  - `7419` records PvE fights in instances: group dungeons, trials, arenas,
    and houses. `7423` (off by default) records the open world,
    delves, and public dungeons (content `overland`) on their own, because those
    fights are short and would push others out of the list (`IsPveRecorded`). The
    game reports delves and public dungeons as dungeons; only a group dungeon has a
    difficulty (`GetCurrentZoneDungeonDifficulty`).
  - `7420` records battlegrounds, one entry per match. Cyrodiil, Imperial City,
    Vengeance, and Jerall Pass have no setting and are never recorded.
  - `7421` is the number of entries kept. It is Fight Stats' own and never reads or
    writes Combat Metrics' `fighthistory`. The slider help estimates memory at
    `BYTES_PER_ENTRY` (40 KB per entry).
  - `7422` records the full fight log (`kpui_fight_log.lua`): every event the tally
    receives, as text chunks of at most 1000 bytes, cut at 8 MB per fight and kept on
    the 3 newest entries only. Read a log with `python _tools/sv_inspect.py --log <n>`.

### Features

| ID | Constant | Default |
| --- | --- | --- |
| `7400` | `KelaPadUI.Setting.PANEL_FEATURES` (panel) | - |
| `7401` | `KelaPadUI.Setting.PANEL_FEATURES_COMPANION` | `true` |
| `7424` | `KelaPadUI.Setting.PANEL_FEATURES_COMPANION_RAPPORT_CHAT` | `true` |
| `7402` | `KelaPadUI.Setting.PANEL_FEATURES_DUNGEON_FINDER` | `true` |
| `7403` | `KelaPadUI.Setting.PANEL_FEATURES_CHAT_TOOLS` | `true` |
| `7404` | `KelaPadUI.Setting.PANEL_FEATURES_MAP_RALLY` | `true` |
| `7406` | `KelaPadUI.Setting.PANEL_FEATURES_ANTIQUITY_LEADS` | `true` |
| `7408` | `KelaPadUI.Setting.PANEL_FEATURES_MAIN_MENU_SHORTCUTS` | `true` |
| `7409` | `KelaPadUI.Setting.PANEL_FEATURES_MAIN_MENU_DASHBOARD` | `true` |
| `7410` | `KelaPadUI.Setting.PANEL_FEATURES_PA_JUNK` | `true` |
| `7411` | `KelaPadUI.Setting.PANEL_FEATURES_PS5_BUTTONS` | `false` |
| `7412` | `KelaPadUI.Setting.PANEL_FEATURES_GAMEPAD_FILTERS` | `true` |
| `7425` | `KelaPadUI.Setting.PANEL_FEATURES_CRAFT_FAVORITES` | `true` |
| `7427` | `KelaPadUI.Setting.PANEL_FEATURES_TOME_CLAIM` | `true` |
| `7428` | `KelaPadUI.Setting.PANEL_FEATURES_GROUP_FINDER_NOTIFICATIONS` | `true` |

`7414` is in the Features block but shows on the Journals and Browsers panel.

- `7427` (auto-claim Tome challenges) is reload-gated. It claims a Tamriel Tomes challenge (a timed
  activity) as soon as it can be claimed, on each progress update and after each claim for the next
  level, and once after login. Each claim prints one colored `[KPUI]` system line with the game's
  "Claimed: x / y" text, and a line when the Tome reaches a new page
  (`kpui_features/kpui_tome_claim.lua`).
- `7428` (Group Finder notifications) is reload-gated and on by default. It searches the Group Finder
  in the background only while the player watches at least one category. What to watch for and how
  often are set on the Group Finder's own Notifications screen, not here. The time between searches
  is per category, 10 seconds to 5 minutes. It pauses while the player is grouped (unless
  "Notify while in a group" is on), has a listing or
  an application, or has the Group Finder open, and holds notifications until combat ends
  (`kpui_group_finder_alerts.lua`). The Join link in the chat line opens the game's own results list
  with the watch's filters and selects the group; joining is the game's button
  (`kpui_group_finder_join.lua`). Searches go through `kpui_features/groupfinder/kpui_group_finder_search.lua`,
  which puts the player's own filters back after each request. The screen's own choices are saved per
  server (`KelaPadUI.GetServerSavedTable("groupFinder")`, `kpui_group_finder_watches.lua`).
- `7424` (rapport changes in chat) follows the Companion information toggle and
  applies at once: the rapport handler reads it each time it would print. The line
  is a local system message (`CHAT_ROUTER:AddSystemMessage`) that only the player sees.
- Except the PS5 button map (`7411`) and rapport chat (`7424`), which apply at once,
  the Features toggles are reload-gated. The PS5 map's checkbox events call
  `kpuiPS5ButtonMap:SetEnabled`, and `KelaPadUI_OnLoaded()` applies the saved value
  too. Leaving the options after changing a reload-gated toggle shows a "reload
  required" dialog (`KELA_OPTIONS_RELOAD_REQUIRED`, with Reload UI and Later). The
  prompt is deferred off the scene-transition callstack, so the reload is requested
  only once the player is done with the options.
- The PersonalAssistant junk toggle (`7410`) is on by default and does nothing when
  PersonalAssistant is not installed or its custom junk rules are disabled.
- Additional gamepad filters (`7412`) gate Antiquities, set-name searches in Item
  Set Collections and transmute reconstruction, provisioning and furnishing recipe
  filters, achievement filters, and future filters.

### Fixes and patches

| ID | Constant | Default |
| --- | --- | --- |
| `7600` | `KelaPadUI.Setting.PANEL_FIXES` (panel) | - |
| `7601` | `KelaPadUI.Setting.PANEL_FIXES_GROUP_MENU` | `true` |
| `7413` | `KelaPadUI.Setting.PANEL_FIXES_BG_U51` | `true` |

Fixes and Patches sits directly below Features. Both toggles are reload-gated.

- `7601` gates `kpui_features/fixes/kpui_group_menu_fix.lua`. The gamepad group
  menu attaches its "Current Group" panel to whichever scene is current when the
  list selection changes, so a rebuild while the menu is closed leaves the panel on
  the HUD scene. The module registers a `SelectedDataChanged` callback on the group
  menu's main list and a `StateChange` callback on `GAMEPAD_GROUP_SCENE`, and
  detaches the panel whenever the group scene is not showing. It hooks no core function.
- `7413` gates `kpui_features/fixes/kpui_basegame_fixes.lua`: L2/R2 battle-round
  paging on the Battleground scoreboard, correct 6v6v6 / 9v9 scoreboard panel
  heights, and an Activity Finder Battleground entry that unlocks as soon as its data
  loads. The module mirrors fixes ZOS is preparing and is deliberately standalone.
  Once a game update ships them, delete the module and its manifest line, and add
  `7413` to `KELA_RETIRED_SETTING_IDS`. The label and tooltip keep the
  `KELA_SETTINGS_FEATURES_BASE_GAME_FIXES*` string IDs so the generated translations
  still apply.

### Account-wide game settings

| ID | Constant | Default |
| --- | --- | --- |
| `7700` | `KelaPadUI.Setting.PANEL_ACCOUNT` (panel) | - |
| `7701` | `KelaPadUI.Setting.PANEL_ACCOUNT_SYNC_COMBAT` | `false` |
| `7702` | `KelaPadUI.Setting.PANEL_ACCOUNT_SYNC_CAMERA` | `false` |
| `7703` | `KelaPadUI.Setting.PANEL_ACCOUNT_SYNC_INTERFACE` | `false` |
| `7704` | `KelaPadUI.Setting.PANEL_ACCOUNT_SYNC_NAMEPLATES` | `false` |
| `7705` | `KelaPadUI.Setting.PANEL_ACCOUNT_SYNC_SOCIAL` | `false` |

The rows follow the game's Options order (Camera, Interface, Nameplates, Social,
Combat) and are built by `KelaAccountSyncRow`, which labels each one with the game's
own panel name.

This panel sits below Fixes and Patches. Its toggles are not reload-gated: each
checkbox fires `KELA_ACCOUNT_SETTINGS_TOGGLED` through its `events` table, and
`kpui_features/kpui_account_settings.lua` acts on the change. That module is the only
code that calls the base-game `GetSetting`/`SetSetting` API, and only with base-game
setting constants, never with Kela IDs. Social and Interface also use the chat APIs
`Get`/`SetChatCategoryColor`, `IsChatBubbleCategoryEnabled` /
`SetChatBubbleCategoryEnabled`, and `Get`/`SetGamepadChatFontSize`.

What each category leaves out, and why:

- **Camera:** inversion, sensitivity, assassination camera, screen shake, and siege
  camera are saved in the client's `UserSettings.txt`, so every character on the PC
  already shares them.
- **Interface:** the text language is a client setting that needs a UI reload.
- **Social:** the keyboard chat text size and minimum opacity are stored per chat
  window by the keyboard chat, and restricted communication is an account control.

Each toggle shares one base-game Options category across every character on the
account (last change wins):

- Turning it on copies the current character's values into
  `KelaPadUIEnhanced_SV.accountGameSettings.categories[<key>].values`.
- At the first `EVENT_PLAYER_ACTIVATED` of a session, values that differ are written
  with `SetSetting`, then `SendAllCachedSettingMessages()` is called.
- The shared copy is re-read when the gamepad Options scenes hide, on
  `EVENT_INTERFACE_SETTING_CHANGED` for the UI, BUFFS, NAMEPLATES, IN_WORLD, CAMERA,
  and CHAT_BUBBLE systems (which covers the HUD editor), and on
  `EVENT_PLAYER_DEACTIVATED`. Nothing is re-read before the login apply has run, so a
  new character never overwrites the shared copy with its old values.
- Saved keys are the constant names (`SETTING_TYPE_UI|UI_SETTING_SHOW_ACTION_BAR`),
  resolved through `_G` at runtime; chat options use `CHAT_COLOR|<category>`,
  `CHAT_BUBBLE|<category>`, and `GAMEPAD_CHAT_FONT_SIZE`. Values are `"1"`/`"0"` for
  booleans, integer strings for lists, formatted numbers for sliders (`%.2f` unless
  the entry sets a format), and `"r,g,b"` for colors. The data is account-wide and
  shared across NA, EU, and PTS.

To add a category, add a `CATEGORIES` entry and its key to `CATEGORY_ORDER` in that
module, allocate the next `77xx` ID with a `KelaAccountSyncRow` row, and list the
settings from the base game's `optionspanel_*_shared.lua`. Skip settings that use
`GetSettingOverride`/`SetSettingOverride`, settings already stored in the client's
`UserSettings.txt`, and settings that are per character on purpose (Gameplay
appearance options).

The Companion information toggle (`7401`) also gates the extra details in the
Collections > Allies > Companions tooltip (`kpui_features/companion/kpui_companion_collections.lua`).
That module stores, per server, build snapshots in
`KelaPadUIEnhanced_SV.servers[world].companionSnapshots.builds` and rapport per
character in `...companionSnapshots.rapport[characterId]`. Snapshots store ability
ids, not names; names are looked up when the tooltip is drawn. It adds no separate setting.

### Trading Interface

| ID | Constant | Default |
| --- | --- | --- |
| `7500` | `KelaPadUI.Setting.PANEL_TRADE` (panel) | - |
| `7501` | `KelaPadUI.Setting.PANEL_TRADE_ENABLED` | `true` |
| `7502` | `KelaPadUI.Setting.PANEL_TRADE_ATT_PERIOD` | `15` |
| `7504` | `KelaPadUI.Setting.PANEL_TRADE_TOOLTIP_TRADINGHOUSE` | `true` |
| `7505` | `KelaPadUI.Setting.PANEL_TRADE_TOOLTIP_BANK` | `true` |
| `7506` | `KelaPadUI.Setting.PANEL_TRADE_TOOLTIP_STORE` | `true` |
| `7507` | `KelaPadUI.Setting.PANEL_TRADE_TOOLTIP_CRAFTING` | `true` |
| `7508` | `KelaPadUI.Setting.PANEL_TRADE_TOOLTIP_GUILDSTAT` | `true` |
| `7509` | `KelaPadUI.Setting.PANEL_TRADE_TOOLTIP_ATTINFO` | `true` |
| `7510` | `KelaPadUI.Setting.PANEL_TRADE_TOOLTIP_LISTINGS` | `true` |
| `7511` | `KelaPadUI.Setting.PANEL_TRADE_TOOLTIP_QUALITY` | `true` |
| `7512` | `KelaPadUI.Setting.PANEL_TRADE_TOOLTIP_PRODUCTION` | `true` |
| `7513` | `KelaPadUI.Setting.PANEL_TRADE_TOOLTIP_COMPONENTS` | `true` |

See `docs/TRADING_HOUSE.md` for what each row controls and which provider it needs.

### Ability Bar

| ID | Constant | Default |
| --- | --- | --- |
| `7800` | `KelaPadUI.Setting.PANEL_ACTIONBAR` (panel) | - |
| `7801` | `KelaPadUI.Setting.PANEL_ACTIONBAR_ENABLED` | `false` |
| `7802` | `KelaPadUI.Setting.PANEL_ACTIONBAR_STACKS` | `true` |
| `7803` | `KelaPadUI.Setting.PANEL_ACTIONBAR_EXPIRY_WARNING` | `3` (seconds, 0 = off) |
| `7804` | `KelaPadUI.Setting.PANEL_ACTIONBAR_RAISE` | `10` (pixels, 0-40) |
| `7805` | `KelaPadUI.Setting.PANEL_ACTIONBAR_SECONDS` (timer numbers) | `false` |
| `7806` | `KelaPadUI.Setting.PANEL_ACTIONBAR_RESOURCE_SHIFT` | `0` (pixels) |
| `7807` | `KelaPadUI.Setting.PANEL_ACTIONBAR_ALWAYS_SHOW` | `false` |
| `7808` | `KelaPadUI.Setting.PANEL_ACTIONBAR_BAR` (timer progress bar) | `true` |
| `7809` | `KelaPadUI.Setting.PANEL_ACTIONBAR_HEALTH_RAISE` | `0` (pixels, -100 to 200) |
| `7810` | `KelaPadUI.Setting.PANEL_ACTIONBAR_GCD_ENABLED` | `false` |
| `7812` | `KelaPadUI.Setting.PANEL_ACTIONBAR_GCD_ORIENTATION` | `0` (0 = horizontal, 1 = vertical) |
| `7813` | `KelaPadUI.Setting.PANEL_ACTIONBAR_GCD_LENGTH` | `1` (0-3 = small, medium, large, extra large) |
| `7814` | `KelaPadUI.Setting.PANEL_ACTIONBAR_GCD_WEAVE_MS` | `300` (ms; 0 = no light attack colour) |

The panel sits below Account-Wide Settings. `7811` is retired.

**`7801` (master switch)**
- Reload-gated. It gates `kpui_features/hud/kpui_action_bar.lua`
  (`KelaPadUI.SetupActionBar`). The module decorates the game's ability bar and does
  not replace it: it adds stack labels on the front buttons (`KelaFrontStack<slot>`)
  and above the back row (`KelaBackBarStack<slot>`), and post-hooks
  `ZO_ActionBarTimer.ApplyAnchor` (raise), `ZO_ActionBarTimer.ApplyStyle` (timer
  mode), and `ZO_ActionBarTimer.UpdateFillBar` (expiry colour and seconds label).
- It stays off when Fancy Action Bar+ (`FancyActionBar`) or Action Duration Reminder
  is loaded, since both replace the back row (the row's `conflicts` list).

**`7802`-`7805`, `7807`, `7808` (shown only while `7801` is on)**
- These rows apply as soon as they change (`7806`, below, too): checkbox `events` and slider
  `changedEvent` fire `KELA_ACTIONBAR_SETTINGS_CHANGED`, and both HUD modules refresh on it.
- While the KelaPadUI settings are open, `kpui_features/hud/kpui_hud_preview.lua`
  shows the ability and attribute bars behind them (`ZO_ContextualActionBar_AddReference`,
  `PLAYER_ATTRIBUTE_BARS:ForceShow`). The game's "Never" choice still hides the bar.
- The timer progress bar (`7808`) and the timer numbers (`7805`, named `..._SECONDS`)
  are independent. The numbers show on a slot with a running effect, with or without
  the bar. With both on they share the strip above the front button, so raise the
  back row a little. The countdown sits at the left of the slot and the stack count
  at the right, both hanging from the front button's top edge (`BACK_LABEL_DROP`,
  `BACK_TIMER_INSET_X`, `BACK_STACK_INSET_X`); the countdown is lifted by
  `BACK_TIMER_LIFT` (2 px) so its smaller text lines up by eye.
- The countdown uses the front bar's format (`ZO_FormatTimeShowUnitOverThresholdShowDecimalUnderThreshold`):
  whole seconds, tenths under 2 s. The text is rebuilt only when the shown value changes.
- The stack font is chosen once, by measurement, from `STACK_FONTS_BACK` (largest
  first): the widest countdown ("8.8") and one digit must fit in the slot width minus
  both insets and a 3 px gap. The choice and the measured widths are logged at Info
  level (`Action bar: back row text: ...`).
- With the bar off, the back row moves up by the freed space (`GetRaisedOffsetY`) and
  its top 12 px (the timer groove in the frame art) are trimmed. The game's `ApplyStyle`
  undoes the trim, so the module re-trims after it.
- Each bar swap resets the slide animation (`PlayBackBarSwapAnimation`); a post-hook on
  `ZO_ActionBarTimer.ApplySwapAnimationStyle` points it back at the raised offset.

**Stack labels, linked timers, and stack sources**
- Stack labels refresh from events that can fire many times a second in a fight
  (slot effect updates, tracked-buff changes, slot updates). They are queued and
  applied at most every 100 ms (`QueueStackRefresh`); settings changes and loading
  screens refresh at once. The tracked-buff handler ignores anything that is not a
  tracked buff on the player or whose count did not change.
- Stack sources: the slot's own effect (`GetActionSlotEffectStackCount`), and player
  buffs listed in `STACK_BUFFS` (`[buff ID] = { slotted skill IDs }`, such as Seething
  Fury for Molten Whip and Crux for Arcanist skills). Each buff has its own
  `EVENT_EFFECT_CHANGED` registration, filtered by ability ID and the player unit. A
  debug log line names each tracked buff the first time it gains stacks.
- A tracked buff's expiry (`timeEnding` from `GetUnitBuffInfo` and
  `EVENT_EFFECT_CHANGED`, in `GetFrameTimeSeconds` time; 0 length means no expiry) is
  stored in `buffEnds` / `buffDurationsMS`. For a slot whose skill is linked to the
  buff and has no timer of its own (`GetActionSlotEffectTimeRemaining` under the
  game's 1000 ms minimum), the remaining time feeds the game's own timers:
  `ActionButton:SetTimer` on the front button and `ZO_ActionBarTimer:SetFillBar` on
  the back row. The game sets these to 0 when a slot's own effect ends, on swaps and
  on slot changes; post-hooks on `SetTimer` and `SetFillBar` put the linked timer back.
  `kelaLinkedTimer` marks a timer as ours, so a fade only clears ours. Calls that set
  a time are ignored, which keeps the hooks from calling themselves.
- Linked timers follow `7802`: when it is off, they go away. They sync with the stack
  refresh (at most every 100 ms), not per frame.

**`7807` (always show back row)**
- The game shows a back slot only while an effect runs on it. Post-hooks on
  `ZO_ActionBarTimer:ApplyStyle`, `SetupBackRowSlot`, and `UpdateFillBar` call
  `ShowIdleSlot`, which shows the slot again when it holds a skill. The ultimate slot
  is left out: it only shows while its own effect runs.
- The game's own state still decides whether a slot can show: `timer.active` (false on
  hotbars without a back row), `timer.showBackRowSlot` (the game's Ability Bar Timers
  and Back Row options), and gamepad mode.
- Turning it off hides each idle slot again (`HasValidDuration` is false).

**`7806` (attribute bar shift)**
- Independent of `7801`. Handled by `kpui_features/hud/kpui_resource_bars.lua`
  (`KelaPadUI.SetupResourceBars`). It moves `ZO_PlayerAttributeMagicka` right and
  `ZO_PlayerAttributeStamina` left by the same amount, and re-applies after the HUD
  manager resets anchors (the `"PropagateSettings"` and `"OffsetsChanged"` callbacks).
- A bar the player moved in Edit HUD keeps that position.

**`7809` (health bar height)**
- Independent of `7801`; handled by the same module as `7806`. It raises
  `ZO_PlayerAttributeHealth` by the slider value (negative lowers it). The siege and
  shield bars are anchored to the health bar and follow it; Magicka and Stamina are
  anchored to the group and stay put.
- It changes only the health bar's own anchor offset, so it composes with Edit HUD.
  A health bar the player moved on its own (after unchecking Combined Resources) keeps its position.

**`7810` (global cooldown bar switch)**
- Reload-gated. It gates `kpui_features/hud/kpui_gcd_bar.lua` (`KelaPadUI.SetupGCDBar`),
  independent of `7801`.
- The bar is a gamepad status bar (`ZO_GamepadStatusBarMedium`) on a dark track. It
  drains while the global cooldown runs, and reads the cooldown's length from
  `GetSlotCooldownInfo` (the entry with the global flag), so nothing is hard-coded.
- A skill with a cast or channel time longer than the global cooldown keeps the bar running for
  that whole time: `EVENT_ACTION_SLOT_ABILITY_USED` reads the time from `GetAbilityCastInfo` for
  the used slot (channeled or not), and an interrupt on the player (`ACTION_RESULT_INTERRUPT`) or
  using another skill ends it.
- It shows only in combat and while the HUD is showing (`ACTION_BAR_FRAGMENT`), so it
  hides with the ability bar.

**Global cooldown bar place, `7812` orientation, `7813` length**
- The bar is registered with Edit HUD (`HUD_MANAGER:RegisterGamepadElement`). Its
  default place is centred under the reticle; the place is saved by the game's HUD
  layout, not by this add-on.
- Edit HUD offers Orientation, Length, and the light attack window as `ENUM` options
  with `dontSave`. They read and write `7812`, `7813`, and `7814`, which the Ability
  Bar settings show too (named sliders, `valueStringPrefix` `KELA_GCD_ORIENTATION` /
  `KELA_GCD_LENGTH`). Both apply live. The bar is anchored by its centre, so a size
  change keeps it where it was placed.
- The bar shows half full while Edit HUD is open, and draws on `DT_HIGH`.

**`7814` (light attack window)**
- The bar turns `ZO_SUCCEEDED_TEXT` for the last `7814` ms of the global cooldown. The
  game has no light attack event or acceptance window, so this is a cue the player
  tunes, not a game rule. `0` turns it off.
- A line on the bar marks where the colour starts, placed against the last global
  cooldown length the game reported (1000 ms until one is seen).
- Edit HUD offers it in 100 ms steps. Its choice names are string IDs
  `KELA_GCD_WEAVE<ms>`, made at setup from `KELA_GCD_WEAVE_VALUE`, because Edit HUD
  names a choice with `GetString(prefix, value)`.

## Screen structure

The settings scene is `kela_options_root`. It contains one gamepad parametric list,
`self.optionsList`, created from the screen's main list. There is no category list
and no separate options panel scene.

`KELA_SETTINGS_CATEGORY_ORDER` in `kpui_core/kpui_settings_gamepad.lua` sets the
display order:

```lua
local KELA_SETTINGS_CATEGORY_ORDER =
{
    KelaPadUI.Setting.PANEL_FEATURES,
    KelaPadUI.Setting.PANEL_FIXES,
    KelaPadUI.Setting.PANEL_ACCOUNT,
    KelaPadUI.Setting.PANEL_ACTIONBAR,
    KelaPadUI.Setting.PANEL_JOURNALS,
    KelaPadUI.Setting.PANEL_FIGHT_STATS,
    KelaPadUI.Setting.PANEL_TRADE,
}
```

`RefreshOptionsList()` clears the list and calls:

```lua
self:AddSettingGroup(panelId, GetString("KELA_SETTINGSYSTEMPANEL", panelId))
```

The category name is attached as the header of the first visible setting in that
group. A setting can still define its own `header` for a section inside a group, such
as `KELA_SETTING_TRADE_TOOLTIP_HEADER`. Do not give the first setting in a group its
own header unless the category header is intentionally being replaced.

The screen uses:

- `self.keybindStripDescriptor` for dismiss, default, and back actions;
- `self.optionsKeybindDescriptor` for list triggers;
- `self.primaryActionDescriptor` for the selected option's primary action.

The primary action keybind is added or removed as the selection changes. It toggles
checkboxes, opens colour pickers, or invokes callbacks.

## Adding a setting

1. **Choose an ID.** Allocate the lowest free number in the feature's block (see
   "Setting ID allocation") and add the constant next to the related group. Never
   reuse a number that has shipped; when a setting is removed, list its ID in
   `KELA_RETIRED_SETTING_IDS`.
2. **Add ordering data.** Add a `{ panel, system, settingId }` entry to
   `KELA_SETTINGS_DATA[panel]` in the desired position. Add `header` only when a
   section heading is needed.
3. **Add control metadata.** Add the control entry to
   `kela_SettingsData[panel][KelaPadUI.Setting.SYSTEM][settingId]` with:
   - `controlType`;
   - `system`, `panel`, and `settingId`;
   - `text` and `tooltipText`;
   - optional `visible`, `enabled`, `requiresReload`, `requiresText`, `addons`, and
     dependency flags.
4. **Add a default.** Add the value to `KELA_SETTINGS_DEFAULTS` as a string.
5. **Add English text.** Add every new `KELA_*` string to `kpui_lang/en.lua` only;
   the other locale files are regenerated at release time (see AGENTS.md).
6. **Gate load-time code.** If the setting is checked once during
   `KelaPadUI_OnLoaded()`, add the check to the bootstrap and set `requiresReload = true`.
7. **Run the audit and parse check.** See `docs/MAINTENANCE.md`.
8. **Test in game.** Confirm the control appears in the right category, the tooltip
   shows the default and reload/apply text, and the value survives a reload.

### Checkbox example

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

### Slider notes

Sliders use `OPTIONS_SLIDER` and must define `minValue` and `maxValue`. Use
`gamepadValueStep` for an absolute step or `gamepadValueStepPercent` for a percentage
step. `showValue` appends the current value to the label. `valueFormat` controls the
displayed value; the ATT period uses `"%d"`. Sliders do not support `events`; set
`changedEvent` to a callback name instead, and it fires (with no arguments) whenever
the value changes.

Read the ATT analysis period through `KelaPadUI.GetATTAnalysisPeriod()`. It falls back
to 15 days and clamps the result to 1-30, so an old or malformed saved value cannot
produce an invalid ATT query window.

### Visibility and dependencies

- `visible` can be a boolean or a function. A function is evaluated each time the list
  is refreshed.
- `enabled` can be a boolean or a function. It greys out a control without hiding it.
- `gamepadHasEnabledDependencies = true` refreshes the list after the checkbox
  changes, revealing or hiding dependent controls.
- `requiresText` adds a custom requirement line to the tooltip. It can be a string or
  a localization ID.
- `addons` lists the other add-ons a setting depends on, using entries from
  `KELA_ADDONS` (each has the add-on's title and an `isLoaded` check on the global the
  feature reads). Groups, each optional:
  - `required`: shows "found" in green or "not found" in red.
  - `oneOf`: at least one must be loaded (the trading providers). A missing entry is
    red only when none of them is loaded.
  - `optional`: the feature works without it; a missing entry is grey.
  - `conflicts`: the feature stays off while one is loaded; "loaded" is red.

  The status is read each time the tooltip is drawn, so it is current without a
  reload. Add an add-on to `KELA_ADDONS` (and to `## OptionalDependsOn` when the
  feature reads its globals) before using it here.

The information tooltip appends any add-on status, the default value, the
immediate/reload note, and any requirement line.

## Resetting settings

Two gamepad dialogs are registered in `Kela_GamepadOptions:InitializeSaveReloadDialog()`:

- `KELA_OPTIONS_RESET_TO_SAVED` restores the last saved account-wide values.
- `KELA_OPTIONS_RESET_TO_DEFAULTS` loads `KELA_SETTINGS_DEFAULTS`.

Both refresh the visible options list after applying the reset. The dialogs appear
on the settings keybind strip only when the matching dirty state is true.

## Testing checklist

- Open KelaPadUI Enhanced, then Settings, and confirm all seven category headings
  are visible in one scrollable list.
- Confirm `Sets` is visible or hidden according to the Item sets setting, `Trait
  Research` according to the Trait research setting, and that Settings still opens
  when either is disabled.
- Toggle each feature and confirm the tooltip says a reload is required (except the
  PS5 button map and rapport chat).
- Change the ATT period with the slider and confirm the value is retained.
- Toggle trading tooltip sub-options and confirm dependent options hide/show.
- Reset to saved values and reset to defaults from a dirty state.
- Fully close the settings scene, reload the UI, and confirm values persist.
