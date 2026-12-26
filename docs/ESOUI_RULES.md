# ESOUI rules and best practices: compliance report

Checked on 11/30/2026, again on 12/07/2026 after the moderator's review of 3.1.0, and on 12/15/2026 after his private-message follow-up (see the review sections below), against "Please read: Before you release a new/update your
addons (rules & best practice)" (<https://www.esoui.com/forums/showthread.php?t=10790>)
and the pages it links. The add-on was at 3.0.1 plus the unreleased globals
namespacing (`dc96600`..`9006115`).

Sources read in full:
- The rules thread itself.
- What add-ons must not do (t=9865).
- Taking over or copying an add-on (p=44591).
- Upload rules (t=11).
- Dependency version checks (t=11595).
- Coding best practices (t=9867).
- Reviving older add-ons (p=44935).
- Libraries and dependencies (t=9149).
- votan's ESO Addon Validation tool page.

Not read: the three wiki.esoui.com pages (AddFilterForEvent, Storing data,
manifest format). They show a bot-verification page, and the rules thread
already covers what they say.

Rules are marked **R** and best practices **BP**, as the thread does.

## Already compliant

| Item | | How |
| --- | --- | --- |
| AI disclosure at the top of the description | R | The first block of `README.md`, so also first on the ESOUI listing. |
| Name contains the original add-on's name | R | "KelaPadUI Enhanced Gamepad UI". |
| Changelog in the Changelog tab, newest first | R | `changelog.txt`, uploaded whole by the release workflow. |
| Clean zip: no hidden files, no executables, no nested archives | R | `_tools/package_addon.py` builds an allowlist and fails on development paths. |
| Only `.lua`, `.xml` and `.dds` loaded | R | The manifest lists nothing else. README and changelog ship as help text only. |
| Nothing from the "must not do" list | R | Details are below this table. |
| No LibStub, no bundled libraries | R | Every library is a separate add-on in `DependsOn` or `OptionalDependsOn`. |
| `APIVersion` is current, at most two values | R | `101051`. |
| One global table | BP | After `dc96600`..`9006115`, the only globals are listed below this table. `lua_names.py` fails on any other. |
| `EVENT_ADD_ON_LOADED` checks the add-on name and unregisters | BP | `KelaPadUI.lua`. |
| No "add-on loaded" chat message | BP | Diagnostics go to LibDebugLogger. Chat output only answers `/pledges` and `/keladiag`, or is a local system line behind a setting (rapport changes `7424`, Tome claims `7427`). Those lines start with a colored `[KPUI]` (`KelaPadUI.Const.ChatLine`). |
| No keybinds used up | BP | The add-on has no `bindings.xml`. |
| Character data keyed by character id | BP | Companion, trait research, dashboard and Character Knowledge use `GetCurrentCharacterId()`. |
| Server-specific data split by server | BP | Trading history is keyed by `GetWorldName()`. |
| Settings shared across servers on purpose | BP | Feature toggles and layout are the same on NA, EU and PTS, which the thread lists as a valid choice. |
| Event filters on high-frequency events | BP | Fight Stats (combat results, unit tag prefix), the action bar (ability id plus `player`) and companion gear (bag id) all filter. Two gaps are listed below. |
| No hooks on shared dialog or keybind dispatchers | BP | The audit fails on them; see AGENTS.md. |
| Conflict with the original add-on handled | BP | The add-on refuses to start while the original `KelaPadUI` is loaded and shows a dialog instead. |

**"Must not do" details:**
- No automation: PersonalAssistant junk and banking rules, and dungeon-finder queueing, run only when you press a button.
- Nothing is sent to chat for other players to see.
- No group data is shared through map pings.
- No visual changes to the world, nameplates or sounds.
- No code runs at the character select or crown store.

**Globals left:**
- `KelaPadUI` and `KelaPadUIEnhanced_SV` (plus the old `kpuiSavedVariables`, kept only for the move).
- `SafeAddString` and the `ZO_CRAFTING_TOOLTIP_STYLES` copy.
- The `KELA_*` string ids. The XML bodies call `KelaPadUI` fields, so no XML handler is a global (review of 3.1.0 below).

## Gaps

| # | Item | | Gap | Effort |
| --- | --- | --- | --- | --- |
| 1 | Credits and licences | R | The description credits only the original author. Data and methods from other add-ons are not credited: see the list below. | S |
| 2 | Copy of an existing add-on | R | Permission from @rkirgizov is still open, and his pages state no licence. Baertram asked on 11/13; we replied on 11/14 that a private message was sent. | Process |
| 3 | `DependsOn` minimum version | R | `## DependsOn: LibSets` has no `>=`. The installed LibSets is `AddOnVersion` 9040. | S |
| 4 | Dependencies at the top of the description | R | LibSets appears only under "Requirements", partway down. Minion users see the top first. | S |
| 5 | Event filters | BP | Fixed (3.2.0): trait research, the companion collections and trading history all register `EVENT_INVENTORY_SINGLE_SLOT_UPDATE` with `REGISTER_FILTER_BAG_ID`, and `EVENT_INTERFACE_SETTING_CHANGED` is filtered too. The `filtered_events` check keeps it that way. | Done |
| 6 | Hook the class, not the object | BP | 18 hooks are on object instances such as `GAMEPAD_TRADING_HOUSE_BROWSE_RESULTS` and `PROVISIONER_MANAGER`. A hook on an instance stops later class hooks by other add-ons from running. | M |
| 7 | Avoid unneeded polling | BP | The dashboard polls its visibility every second for the whole session. | S |
| 8 | Unique saved-variable name | BP | `kpuiSavedVariables` is also the original add-on's name. It was kept so upgrades carry over, and both can't run together because of the guard, but the thread asks for a name clearly tied to the add-on. | M (migration) |
| 9 | Chat output | BP | Companion rapport changes print a chat line on every change while the Companion feature is on, with no setting of its own. | S |

**Missing credits (gap 1):**
- Combat Metrics and LibCombat (Solinur): fight calculation methods and effect ids.
- HodorReflexes: buff ids.
- BSC's Advanced Synergy: synergy cooldown ids.
- code65536's LibCodesCommonCode (CombatAlerts) and CrutchAlerts: the group-instance test and arena zone ids.
- UESP: the antiquity lead data, under CC BY-SA 2.5. That licence requires attribution, and the source file has it but the description does not.

**Noted, no change needed:**
- **Group damage taken listener:** it registers `EVENT_COMBAT_EVENT` for six damage results with no unit-type filter. Hits on other group members carry no unit type, so the filter can't be used. It is only registered while Fight Stats records (PvE and battlegrounds), and it does a single table lookup per hit. LibCombat registers the same events.
- **Fresh table instead of `KelaPadUI = KelaPadUI or {}`:** the thread suggests the latter, but it would merge our table with the original add-on's. A fresh table plus the conflict guard is safer.

## Review of 3.1.0 (ESOUI comment 203107, 12/06/26)

Baertram's automated review of `KelaPadUIEnhanced-3.1.0.zip` (comment 203107,
12/06/26). He asked that false positives go to him by private message. Each
finding has one decision:

- **Fixed:** changed in the code. The check in the last column keeps it fixed.
- **By design:** kept on purpose. The reason is written in the allowlist the
  check reads, so a new case without a reason still warns.
- **False positive:** the finding is wrong. The evidence is what to send him.

Base-game evidence comes from the local `esoui-sourcecode` copy (`esoui/`) and
`ESOUIDocumentation.txt`. The moderator's XSD is not in that copy, so the XML
rule is derived from the base game's own tags (the `xml` check).

| # | Finding | Decision | Evidence | Change, or the reason it stays | Guard |
| --- | --- | --- | --- | --- | --- |
| 1 | Global functions: `Kela_GamepadOptions_OnInitialize`, `KPUI_GamepadTooltip_OnInitialized`, `Kela_Sets_OnInitialize`, `Kela_Sets_List_OnInitialize`, seven `KPUI_*_OnInitialize` | Fixed | The XML `<OnInitialized>` bodies are Lua, so they can call a field. The base game does: `ZO_PopupList.OnControlInitialized(self)` (`esoui/common/zo_popuplist/zo_popuplist.xml:44`). | Each is a field of `KelaPadUI` (`KelaPadUI.SetsOnInitialize`, `KelaPadUI.GamepadTooltipOnInitialized`, and so on). The XML bodies call `KelaPadUI.X(self)`; the handler attribute names are unchanged. | `lua_names` (no global), `handlers` (an XML call with no definition is an error) |
| 2 | Global function `getStyleHeaderLine` (`kpui_utils.lua`) | Fixed | Its only caller is `kpui_info_tooltip.lua`. No sibling add-on and no base-game file calls it (grep of the add-ons folder and `esoui/`). | Now `KelaPadUI.GetStyleHeaderLine`. The wording that named it as an allowed global in AGENTS.md, TODO.md and DEVELOPMENT_NOTES.md changed to match (a rule change; see "Notes for the user" below). | `lua_names` |
| 3 | XSD: `horizontalAlignment` on `Control` (`kpui_templates.xml:3`, `kpui_tradinghouse_gamepad.xml:9`) | Fixed | The base game sets `horizontalAlignment` on Label and Button only; none of its 5,560 `Control` tags has it. | Removed from the two `Control` elements. The child Label keeps `LEFT`, so nothing moves. | `xml` |
| 4 | XSD: `font` on `TopLevelControl` (`kpui_sets_list_gamepad.xml:40`) and on the five header `Control`s (lines 50 to 90) | Fixed | The base game sets `font` on Label, Button, EditBox and a few others, never on `Control` or `TopLevelControl`. The header text font is `ZoFontGamepad27`, from `ZO_GamepadInteractiveFilterHeaderAppearance`. | Removed. Nothing changes on screen. The author's `ZoFontGamepadCondensed27` was never applied, so the header keeps `ZoFontGamepad27`. | `xml` |
| 5 | Not in the report: the row labels ask for `ZoFontGamepadCondensed22` (`kpui_sets_list_gamepad.xml:21,29`) | Fixed | The font is not in the base game (no hit in the source or the docs). The row code already set `ZoFontGamepadCondensed25` at run time. | The XML names `ZoFontGamepadCondensed25`, and the run-time override is deleted. The final font is the same. | `fonts` |
| 6 | Unverified global `ZO_BATTLEGROUND_SCOREBOARD_PLAYER_SMALL_ROW_HEIGHT_GAMEPAD` (`kpui_basegame_fixes.lua:293`) | By design | Not in `ESOUIDocumentation.txt` and not in the live base-game source (grep of both). The PTS branch defines it: `esoui/ingame/battleground/battlegroundscoreboard.lua:45` sets `ZO_BATTLEGROUND_SCOREBOARD_PLAYER_SMALL_ROW_HEIGHT_GAMEPAD = 32`, used at line 1197 (`git grep` of `origin/pts`, commit `559f1a7c`, 12.2.0). The code is a probe for that official fix (comment at lines 291-292). An undefined global reads as nil, so the probe is safe while the name is absent from live. | Kept, with the reason in `UNVERIFIED_GLOBAL_REASONS`. Once the fix is live the name is defined and the layout patch switches off. | `unknown_names` (a new unlisted name warns) |
| 7 | Slash commands not registered from `EVENT_ADD_ON_LOADED`: `/keladiag` (`kpui_diag.lua`), `/pledges` and `/pledge` (`kpui_features/dungeon_finder/kpui_dungeon_finder.lua`) | Fixed | They were top-level `SLASH_COMMANDS[...]` assignments, so they ran when each file loaded. | `KelaPadUI.RegisterPledgeCommands()` runs every time, so `/pledges` works whatever the dungeon-finder setting is, as before. `KelaPadUI.RegisterDiagnosticsCommand()` is guarded, because `kpui_diag.lua` is opt-in (its manifest line is commented out). Both are called from `KelaPadUI_OnLoaded`. | `slash` |
| 8 | SavedVariables: `ZO_SavedVars:NewAccountWide('KelaPadUIEnhanced_SV')` ("maybe intended?") | By design | Already recorded above under "Settings shared across servers on purpose". Feature toggles and layout are the same on NA, EU and PTS. | No code change. Listed in `ACCOUNT_WIDE_SAVED_VARS` with the reason. | `saved` |
| 9 | DXT1 texture `kpui_textures/traded.dds` (64x64) | By design | The header is DXT1. 173 of its 256 blocks use DXT1's 1-bit transparent index (colour0 <= colour1 with index 3), so the icon's background is transparent. DXT5 would re-encode each colour block in four-colour mode, a lossy change, and the repo has no encoder. | Not re-encoded. Listed in `DDS_DXT1_ALLOWED` with the evidence. The artist can decide later. | `dds` |
| 10 | "Local reference to global missing" for `KelaPadUI` in every file | Fixed | Best practice: a local is cheaper to read on every access than a global. | 63 files start with `local KelaPadUI = KelaPadUI` above their first use. Exempt: `kpui_constants.lua` (creates the table) and `kpui_lang/` (loads before it). The generated data file keeps the line above its generated block, which the generator leaves alone. | `local_alias` |
| 11 | Defensive `pcall()`: 34 sites in 11 files | Fixed for 21; 13 kept by design | Each site was read on its own (calls checked against the game API documentation, the base-game source and the other add-ons' source). 20 wrapped a call that cannot raise with the arguments it gets, so the `pcall` only hid bugs: they were removed, along with the existence tests on documented game functions next to them. The `os.date` call in the diagnostics file, which can raise for a huge time value, got a range check instead. | The 13 left guard a real failure: another add-on's function (Loot Log's refresh loop, Raidificator, MasterMerchant's tooltip call), a page or source function that must not close its screen (each logged), a whole-fight builder (logged), the one dialog, and the opt-in diagnostics dump. Each file's reason is in `PCALL_REASONS`. | `pcall` (a new pcall without a reason warns) |
| 12 | "Unnecessary existence check on documented ESO global" (21 sites in the report) | Fixed (13 tests first; the kept ones were wrong and are removed since 12/26/26, see the correction below) | The premise is wrong. None of the global names in the report appears in `ESOUIDocumentation.txt` (all 19 checked). The only `SCENE_MANAGER` hits are the constants `SCENE_MANAGER_MESSAGE_ORIGIN_INGAME`, `_INTERNAL` and `_PREGAME`, which are different names. The test that is never needed is one on a name the base game defines at the top level of its UI source (for example `SCENE_MANAGER` at `esoui/ingame/scenes/ingamescenemanager.lua:688`), which loads before any add-on. | 13 tests on top-level names removed: the 8 sites in the report (`GAMEPAD_RIGHT_TOOLTIP`, `HUD_MANAGER`, `SI_DERIVEDSTATS2`, `ZO_FormatTimeLargestTwo`, `ZO_GROUP_FINDER_MODES`, `SCENE_MANAGER`, `ZO_GuildBank_Gamepad`) and 5 more of the same kind (`SCENE_MANAGER` and `ZO_QUEST_JOURNAL_MODE` in the shortcuts, `ZO_MENU_MAIN_ENTRIES`, `ESO_Dialogs`). Where a test guarded a `return`, its dead fallback went too (`GetTimeText`, `GetPowerName`). Kept: 13 report sites that test an object or a method the base game does not define at top level (for example `COMPANION_SKILLS_DATA_MANAGER`, set in a constructor at `companionskillsdatamanager.lua:8`), and 7 `x and NAME or y` value uses, which are not tests. | `base_guards` (a test on a top-level base name warns); after the follow-up below, `guards` (error) |
| 13 | Redundant `bagId` check: `kpui_companion_collections.lua` | Fixed | The single registration carries `REGISTER_FILTER_BAG_ID, BAG_COMPANION_WORN`, so the engine calls the callback only for that bag. The base game filters this event the same way (`esoui/ingame/companion/keyboard/companioncharacterwindow_keyboard.lua:102`). | The `bagId` test is removed; the callback checks `HasActiveCompanion()` only. | `filtered_events` (warn) |
| 14 | Redundant `bagId` check: `kpui_trait_research_gamepad.lua` | Fixed after Baertram's follow-up (first answered as a false positive) | The same callback, `OnInventorySlotChanged`, is also registered without a filter for `EVENT_INVENTORY_SLOT_LOCKED` and `EVENT_INVENTORY_SLOT_UNLOCKED` (lines 1834-1835). Those events pass a `bagId` (`ESOUIDocumentation.txt` lines 27754-27755) and cannot be narrowed to the three bags, so the test is needed for them. | Baertram's reply: one callback for filtered and unfiltered events is the problem. The base game filters the lock events by bag too (`companioncharacterwindow_keyboard.lua:105,108`), so the add-on now registers all three events per bag with `REGISTER_FILTER_BAG_ID`, and the callback compares nothing. | `filtered_events` (error: one callback registered both with and without a filter) |
| 15 | `EVENT_INTERFACE_SETTING_CHANGED` registered without a filter (`kpui_account_settings.lua`) | Fixed; a real bug | The event passes `(settingSystemType, settingId)` (`ESOUIDocumentation.txt` line 28265). The callback read the second value and compared it with the `SETTING_TYPE_*` constants, which are system types, so HUD-editor changes were not reliably captured. | One registration per watched system (six), each with `AddFilterForEvent(..., REGISTER_FILTER_SETTING_SYSTEM_TYPE, <system>)` in one call. The callback only schedules the capture. One release-note bullet in `docs/UNRELEASED.md`. | `filtered_events` (warn) |

**False positives and by-design items for the reply to Baertram (private message):**
- Item 14 is no longer a false positive: see the follow-up below.
- Item 12: the "documented" premise does not hold. None of the flagged globals is in `ESOUIDocumentation.txt`. They are defined at the top level of the base game's UI source, for example `SCENE_MANAGER` at `esoui/ingame/scenes/ingamescenemanager.lua:688` and `HUD_MANAGER` at `esoui/ingame/hud/hudmanager.lua:516`. The tests we first kept were removed on 12/26/26: see the correction below.
- Item 6: the probe for `ZO_BATTLEGROUND_SCOREBOARD_PLAYER_SMALL_ROW_HEIGHT_GAMEPAD` stays. The name is not in the live source or the docs. It is defined on the PTS branch (`esoui/ingame/battleground/battlegroundscoreboard.lua:45`, commit `559f1a7c`, 12.2.0), so the probe is for that official fix.
- Item 8: the account-wide saved variable is intended (one copy for every character and server on the account).
- Item 9: `traded.dds` stays DXT1 for its 1-bit transparency (the block count is in the evidence above).
- Item 11: the 13 remaining `pcall()` sites each guard a real failure; the reasons are listed per file in `PCALL_REASONS`.

**Noticed while doing this, not changed:**

**Notes for the user:**
- AGENTS.md's list of allowed globals no longer names `getStyleHeaderLine` or the XML handlers, because they are now `KelaPadUI` fields. This changes a documented rule; please confirm it.

## Follow-up from Baertram (private message, 12/10/26)

Two points, both now enforced by `esoui_rules.py`:

- **One callback, one kind of registration.** A callback registered for a filtered event and an
  unfiltered one has to test in its body what the filter does for the first. Give each event its
  own callback (calling a shared function), or filter every registration. Check: `filtered_events`
  (error). Trait research now filters all three inventory events by bag.
- **Do not make the code assume; check in game.** A test for something that never exists is dead
  code. Verify a name with `/script d(NAME)` (open the scene first when the game creates the object
  on first use) and test only what can really be missing: an optional add-on, an object the base
  game builds inside a function, a deliberate probe. Check: `guards` (error) finds tests on a
  documented API name (always defined), on a top-level base name in any form (`NAME and NAME(...)`,
  `type(NAME) == "function"`, `not NAME`), and on a name that no source defines. About 60 such tests
  were removed (the dashboard, shortcuts, diagnostics, antiquity, recipe filter, Edit HUD and
  keybind code). `FancyActionBar` stays as a listed probe (`UNVERIFIED_GLOBAL_REASONS`): it is not
  installed here, so check `/script d(FancyActionBar)` where it is.

Correction (12/26/26): the check above had two blind spots, now closed.

- It never matched `type(NAME) == "function"`, because strings are emptied before the match, nor
  `NAME ~= nil` after `return`. 30 needless tests were left; they are removed.
- It took an object assigned in a constructor for one that can be missing, and we told Baertram so
  (`COMPANION_SKILLS_DATA_MANAGER`). The base game calls that constructor at file scope
  (`esoui/ingame/skills/companionskillsdatamanager.lua:198`), so the object exists before any add-on
  loads. The tests on it and on 7 other managers created the same way are removed.
- Scenes and gamepad screens that the base game creates from XML: all 29 we tested were checked in
  game and exist when the add-on's files load, so those tests are removed too. The names are in
  `CONFIRMED_AT_LOAD`; a new test on one of them fails the audit.

## Replaced base-game methods (kept on purpose)

`kpui_features/kpui_info_tooltip.lua` replaces four methods of the game's `ZO_Tooltip` on the two
gamepad item tooltips (the instances, not the class): `AddTypeSlotUniqueLine`, `AddItemValue`,
`AddPoisonInfo` and `AddEnchant`. `AddItemTitle` is wrapped (it calls the game's method). A post-hook
cannot do this, because it cannot remove the lines the game's method adds, and the item tooltip layout
is the add-on's main feature. Each replacement keeps the game's signature. The reason and the known
differences from the game's method are in `REPLACED_BASE_METHODS` (`_tools/esoui_rules.py`) together
with a fingerprint of the base body each one was last reconciled with; the `replaced` check warns when
the game changes one, so a game update cannot leave a stale copy unnoticed. The add-on's own layout
functions (`LayoutSetTooltip`, `LayoutTradingTooltip` and the others) live in
`KelaPadUI.TooltipLayouts`, not on the game's `ZO_Tooltip` class.

## Enforcement

This review is kept up to date by tools, not memory:

- **`_tools/esoui_rules.py` checks every rule a script can check.** It covers:
  - versioned `DependsOn`, `APIVersion` count and saved-variable names;
  - the AI disclosure, the `Requires:` line and the credits (`CREDITED_SOURCES`);
  - chat output (`CHAT_OUTPUT_ALLOWED`) and sending chat;
  - LibStub and bundled libraries;
  - filters on high-frequency events;
  - object hooks on global classes;
  - XML attributes the base game never sets on an element (`xml`), and XML calls to handlers nothing defines at the top level of a Lua file, or that the manifest loads after the XML file that calls them (`handlers`);
  - slash commands set when a file loads (`slash`), filters for interface settings and bag-filtered callbacks (`filtered_events`);
  - account-wide saved variables (`saved`), DDS formats (`dds`), a `pcall()` with no reason (`pcall`), and the local `KelaPadUI` alias (`local_alias`);
  - existence tests on names that always exist or exist nowhere (`base_guards`, `guards`), `ZO_`/`SI_` names (`unknown_names`) and font names (`fonts`);
  - one callback registered both with and without an event filter (`filtered_events`).

  The last three need the local `esoui-sourcecode` copy. Without it each reports one "skipped" warning, as CI does.

  Its errors fail the audit (and with it CI, the release workflow and the factory
  gates). Its warnings, such as a comment naming an uncredited source, show in the
  factory gates and in `--report`.
- **`_tools/lua_names.py` keeps the one global table.**
- **AGENTS.md "ESOUI rules"** and the factory review rubric tell implementers and
  reviewers the rest: no polling where an event exists, credit what you take, and
  record decisions here.
- **Before each release,** `python _tools/esoui_rules.py --report` writes a report
  in the shape of the moderator's (findings, then the globals per file).

When the tool first ran, it found the trial and arena achievement data taken
from Pithka's Achievement Tracker, which had no credit; the Credits now name it.

## Status (12/15/2026)

| Step | Result |
| --- | --- |
| 1 Credits | Done. Every source is credited in `README.md` and `README.bbcode`, including UESP's CC BY-SA 2.5 link. |
| 2 Original author | Open, and the user's to do: contact the ESOUI admins after about 12/12. |
| 3 Manifest | Done. `## DependsOn: LibSets>=9040`, and `## Description:` starts with "Requires LibSets". The audit now compares dependency names without the `>=` suffix. |
| 4 Description | Done. A "Requires: LibSets" line follows the AI disclosure. |
| 5 Event filters | Done. Trait research registers the slot update, lock and unlock events, each filtered, for the backpack, bank and subscriber bank. Trading history registers backpack and craft bag, each with bag and reason in one filter call. |
| 6 Class hooks | Done where it applies; see below. |
| 7 Dashboard poll | Kept on purpose; see below. |
| 8 Saved-variable name | Done. The saved variables are `KelaPadUIEnhanced_SV`. The manifest still declares `kpuiSavedVariables`, and `MigrateSavedVariables` in `KelaPadUI.lua` moves that table to the new name on the first load and clears the old one (after the check for the original add-on). |
| 9 Companion chat line | Done. It is local only (see below), and the new setting `7424`, "Rapport changes in chat", turns it off. |
| 10 ESOUI review of 3.1.0 (comment 203107) | Done in code. Every finding has a decision in the review section, and `esoui_rules.py` guards each one. The false positives go to Baertram by private message. |

**Step 6, hooks:**
- Moved to their global classes: `ZO_GamepadTradingHouse_CreateListing` (`Showing`, `Hiding`, `SetListingPrice`) and `ZO_ProvisionerManager` (`GetRecipeListData`).
- The other hooks stay on the objects. Their classes are file-local in the base game (`ZO_GamepadTradingHouse_Sell`, `_Listings`, `_BrowseResults`, `ZO_GamepadCollectionsBook`, `ZO_GroupMenu_Gamepad`, `Battleground_Scoreboard_Fragment`), so no add-on can hook those classes by name, and an object hook cannot hide anyone's class hook.
- No installed add-on hooks any of these objects.

**Step 7, dashboard poll:**
- A scene callback or fragment state hook ran add-on code inside the main menu's hide transition. That tainted the transition and broke Tamriel Tomes' protected catalog request.
- An `OnEffectivelyShown` handler would put add-on code in the same transition. So the one-second `IsHidden` check stays: it is the only safe way to notice the panel is showing, and it refreshes rows only while the menu is open.

**Step 9, companion chat line:**
- `CHAT_ROUTER:AddSystemMessage` only formats the text and fires the local `FormattedChatMessage` callback (System category) for this client's chat windows (`ingame/chatsystem/chathandlers.lua`). It never reaches the server or another player.
- Nothing in the add-on sends chat. The only chat-box use is the sets browser's "WTB" action, which pre-fills the input with `CHAT_SYSTEM:StartTextEntry`; the player still presses Enter to send. The rules allow that.

## Plan

Steps 1 to 4 are rule fixes and go first. 5 to 7 are small code changes. 8 and 9
need a decision.

1. **Credits** (`README.md` Credits, regenerate `README.bbcode`): add every
   source listed under gap 1, the UESP data with its CC BY-SA 2.5 link, and the
   AI-assisted research note the thread asks for.
2. **Original author.**
   - Wait for a reply until about 12/12, four weeks after the private message.
   - Then message the ESOUI admins (Dolby, Cairenn), as the thread says: ask to
     be added to the original add-on's team, or confirm that a successor is
     acceptable.
   - Reply to Baertram on the comments page with the status and the globals fix.
   - This step is the user's to do; no code changes.
3. **Manifest:** `## DependsOn: LibSets>=9040`. Also say "Requires: LibSets" at
   the start of `## Description:`.
4. **Description:** add a one-line "Requires LibSets" right after the AI
   disclosure, before "At a glance".
5. **Event filters:**
   - Trait research: one registration per bag it reads (backpack, bank,
     subscriber bank, craft bag, house banks), each with
     `REGISTER_FILTER_BAG_ID`.
   - Trading history: add `REGISTER_FILTER_BAG_ID, BAG_BACKPACK` in the same
     `AddFilterForEvent` call as the reason filter.
6. **Class hooks:** for each of the 18 instance hooks, find the class that
   defines the method in the base-game source and hook that instead. Keep a hook
   on the instance only where the method is set on the instance itself.
7. **Dashboard:** replace the one-second poll with the scene and fragment state
   callbacks it already depends on.
8. **Saved-variable name:** move to `KelaPadUIEnhanced_SV`.
   - On first load, copy `kpuiSavedVariables` into it, mark the old table
     migrated, and clear it after a reload. This follows the migration recipe in
     the rules thread.
   - Needs a careful phase and an in-game check with real saved data.
9. **Companion chat line:** add a "Rapport changes in chat" setting, or drop the
   line.
