# KelaPadUI TODO

Open and deferred work only. When an item is done, call it out in `docs/UNRELEASED.md`
and remove it here.

## Open work

- Remove the seven frozen legacy XML files by porting their controls to Lua, and delete each
  entry from `XML_ALLOWLIST` in `_tools/audit_addon.py` as it goes.

## Condensing the code

Do these after the Group Finder release, one at a time, with an in-game test after each. Nothing
should change for the player. The savings are estimates.

1. **Small copies (about 40 lines).** `ResolveText`, `Log`, `ForEachSlot`, `GetLabel` and
   `GetAbilityText` exist in two or three files each. `KelaPadUI.Sheet:GetColumnHeight` is never
   called.
2. **Trading (300 to 400 lines).** `LayoutSmithingTradingTooltip` repeats its code for the source and
   result item, `MainInfoOnInitialize` builds each price row by hand, and the bank and store hooks
   repeat the same tooltip call. Last, because it needs the most testing.
