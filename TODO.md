# KelaPadUI TODO

Open and deferred work only. When an item is done, call it out in `docs/UNRELEASED.md`
and remove it here.

## Open work

- Remove the seven frozen legacy XML files by porting their controls to Lua, and delete each
  entry from `XML_ALLOWLIST` in `_tools/audit_addon.py` as it goes.

## Condensing the code

- Small copies (about 40 lines): `ResolveText`, `Log`, `ForEachSlot`, `GetLabel` and
  `GetAbilityText` exist in two or three files each, and `KelaPadUI.Sheet:GetColumnHeight` is never
  called. Nothing should change for the player.
