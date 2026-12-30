# ESOUI rules: decisions

ESOUI's rules are in "Please read: Before you release a new/update your addons (rules & best
practice)" (<https://www.esoui.com/forums/showthread.php?t=10790>). `_tools/esoui_rules.py` checks
what a script can, and the audit fails on its errors. This file keeps what a script cannot say: what
is open, what we do on purpose, and which review findings were wrong. The finished work is in git.

## Open

- **Original author:** permission from @rkirgizov is still open, and his pages state no licence. The
  next step, for the maintainer, is to ask the ESOUI admins whether a successor is acceptable.

## On purpose

| What | Why |
| --- | --- |
| Settings shared across servers | Feature toggles and layout are the same on NA, EU and PTS. Listed in `ACCOUNT_WIDE_SAVED_VARS`. |
| `KelaPadUI = {}` instead of `KelaPadUI or {}` | The usual form would merge our table with the original add-on's. The add-on also refuses to start beside it. |
| `traded.dds` is DXT1 | It uses DXT1's 1-bit transparency; re-encoding would lose quality. Listed in `DDS_DXT1_ALLOWED`. |
| 13 `pcall()` sites | Each guards a call that can really raise. The reasons are in `PCALL_REASONS`. |
| Dashboard checks once a second whether it is visible | Add-on code in the main menu's hide transition broke Tamriel Tomes' protected request. |
| Trait research has a 15-second timer | No event fires when research finishes. It runs only while the page is open. |
| Group damage taken has no unit-type filter | Hits on other members carry no unit type. It is registered only while Fight Stats records. |
| Hooks on objects such as `GAMEPAD_GROUP_MENU` | Their classes are file-local, so the class cannot be hooked. |
| Probe for `ZO_BATTLEGROUND_SCOREBOARD_PLAYER_SMALL_ROW_HEIGHT_GAMEPAD` | Defined only on the test server (12.2.0). It turns our fix off once the game has its own. |
| Local chat lines (rapport, Tome claims, Group Finder) | Only the player sees them, and each has a setting. "WTB" only fills the chat box (`StartChatInput`); the player sends it. |
| Our tooltip class overrides methods of `ZO_GamepadTooltip` | `KPUI_GamepadTooltip` inherits it and overrides `Initialize`, `InitializeTooltip`, `ClearLines` and `ClearStatusLabel` on our own object. The game's class and its tooltips are untouched. Its layout call is a copy because the game's is a local function. |
| Larger text in the game's menus | Row setups call `SetFont` on the game's labels, and `RedefineTooltipStyles` changes the shared tooltip styles. The game has no setting for either, and readable text is a main feature. A cleaner way would replace it. |
| The sales graph uses Arkadius Trade Tools' internals | `KelaAddGraphDot` replaces `AddDot` on our own graph, and reads its fields, to draw the current TTC and ATT prices as wider marks. ATT's graphs are untouched. Check it after an ATT update. |

## False positives

- `KelaPadUI` has no local alias in `kpui_constants.lua`: that file creates the table.
- `MAIN_MENU_GAMEPAD_SCENE.kelaMenuHeaderRegistered` is our own flag, not a game name.

## Replaced base-game methods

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

## Reviews

| Review | Result |
| --- | --- |
| 3.1.0 (comment 203107, 12/06/26) | Fixed: global functions, XML attributes, slash commands at load, local alias, 21 `pcall()`s, needless existence tests, event filters. |
| Follow-up (12/10/26) | Fixed: one callback used with and without a filter; about 100 more needless tests. |
| 3.2.1 (comments 203880 and 203881, 12/28/26) | Fixed: `.bat` and `.sh` files in the zip, saved variables created by hand, events registered at load, needless `or`, two existence tests. |

Before a release, `python _tools/esoui_rules.py --report` lists findings the way the moderator's scan
does. For a new review, fix each finding or explain it here, and add a check to the script when it
can find the problem.
