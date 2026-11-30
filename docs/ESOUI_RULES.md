# ESOUI rules and best practices: compliance report

Checked on 11/30/2026 against "Please read: Before you release a new/update your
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
| No "add-on loaded" chat message | BP | Diagnostics go to LibDebugLogger. Chat output only answers `/pledges` and `/keladiag`. |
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
- `SafeAddString`, the `ZO_CRAFTING_TOOLTIP_STYLES` copy and `getStyleHeaderLine`.
- The XML handler names and the `KELA_*` string ids.

## Gaps

| # | Item | | Gap | Effort |
| --- | --- | --- | --- | --- |
| 1 | Credits and licences | R | The description credits only the original author. Data and methods from other add-ons are not credited: see the list below. | S |
| 2 | Copy of an existing add-on | R | Permission from @rkirgizov is still open, and his pages state no licence. Baertram asked on 11/13; we replied on 11/14 that a private message was sent. | Process |
| 3 | `DependsOn` minimum version | R | `## DependsOn: LibSets` has no `>=`. The installed LibSets is `AddOnVersion` 9040. | S |
| 4 | Dependencies at the top of the description | R | LibSets appears only under "Requirements", partway down. Minion users see the top first. | S |
| 5 | Event filters | BP | Trait research listens to `EVENT_INVENTORY_SINGLE_SLOT_UPDATE` with no filter. Trading history filters by reason but not bag. | S |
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

## Enforcement

This review is kept up to date by tools, not memory:

- **`_tools/esoui_rules.py` checks every rule a script can check.** It covers:
  - versioned `DependsOn`, `APIVersion` count and saved-variable names;
  - the AI disclosure, the `Requires:` line and the credits (`CREDITED_SOURCES`);
  - chat output (`CHAT_OUTPUT_ALLOWED`) and sending chat;
  - LibStub and bundled libraries;
  - filters on high-frequency events;
  - object hooks on global classes.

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

## Status (11/30/2026)

| Step | Result |
| --- | --- |
| 1 Credits | Done. Every source is credited in `README.md` and `README.bbcode`, including UESP's CC BY-SA 2.5 link. |
| 2 Original author | Open, and the user's to do: contact the ESOUI admins after about 12/12. |
| 3 Manifest | Done. `## DependsOn: LibSets>=9040`, and `## Description:` starts with "Requires LibSets". The audit now compares dependency names without the `>=` suffix. |
| 4 Description | Done. A "Requires: LibSets" line follows the AI disclosure. |
| 5 Event filters | Done. Trait research registers one filtered listener each for the backpack, bank and subscriber bank. Trading history registers backpack and craft bag, each with bag and reason in one filter call. |
| 6 Class hooks | Done where it applies; see below. |
| 7 Dashboard poll | Kept on purpose; see below. |
| 8 Saved-variable name | Done. The saved variables are `KelaPadUIEnhanced_SV`. The manifest still declares `kpuiSavedVariables`, and `MigrateSavedVariables` in `KelaPadUI.lua` moves that table to the new name on the first load and clears the old one (after the check for the original add-on). |
| 9 Companion chat line | Done. It is local only (see below), and the new setting `7424`, "Rapport changes in chat", turns it off. |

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
