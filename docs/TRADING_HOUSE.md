# KelaPadUI Enhanced Trading House

This document covers the trading-house modules, their dependencies, stored
history, settings, and the checks to run after an ESO update.

## Dependencies and startup gate

Trading features use any of these optional data providers:

- Tamriel Trade Centre (TTC): price data.
- Arkadius Trade Tools (ATT): sales data and guild colours.
- Master Merchant (MM): sales average, and the price range when it has cached the item's graph.

`KelaPadUI_OnLoaded()` in `KelaPadUI.lua` starts the trading features when at least
one provider is loaded and the master setting is on:

```lua
local hasTradingProvider = TamrielTradeCentre ~= nil or ArkadiusTradeTools ~= nil or MasterMerchant ~= nil
if hasTradingProvider and IsFeatureEnabled(KelaPadUI.Setting.PANEL_TRADE_ENABLED) then
    KelaPadUI.InitializeTradingHistory()
    KelaPadUI.SetupTradingHouse()
    KelaPadUI.SetupCraftingStation()
end
```

TTC-only, ATT-only, and MM-only setups are supported. The trading panel enables the
master checkbox when a provider is installed, and hides the rows of an absent
provider. The saved value is never forced off, so installing a provider later works
after `/reload`. The master toggle is reload-gated.

The other-quality price rows need a valid item link per quality. They use the
optional `LibItemLink` library (the call is guarded; the rows are skipped without
it). `LibItemLink` is in `OptionalDependsOn` so it loads first when present.

When one provider has a price, it supplies the recommended price and deal rating.
When two or three do, the recommended price is their average (`KelaPadUI.GetEffectOfDeal`).
A provider without data shows `N/A` in its columns.

ATT-only features (the sales graph and guild statistics) are hidden with TTC only,
and the core guild-selection dialog stays in use. `KPUI_Graph` is a plain custom
template that creates an ATT graph child at runtime only when ATT is present, so the
XML does not depend on ATT's templates at load time.

### Price providers

The item tooltip reads prices through `PRICE_PROVIDERS` in `kpui_tradinghouse_data.lua`
(`KelaPadUI.GetPriceSummary`). TTC, MM, and ATT each return the same shape, so a new
source is one entry. The tooltip's first line holds the base-game value and the
recommended price; each provider gets a line below it.

MM is read through `GetMasterMerchantStats`, which calls
`MasterMerchant:GetTooltipStats(link, true, false)` under `pcall`. It returns
`avgPrice`, `numSales`, `numItems` and, when cached, `graphInfo.low` / `.high`. Its
`numDays` (the age of the oldest sale in the whole history) is not shown.

`KelaPadUI.GetPriceInfoTTCATT` returns the TTC and ATT tables as before, plus a fifth
value (any provider has a price). The MM table rides on both as `.Providers.MM`, so
call sites that pass TTC and ATT along need no new argument. `KelaPadUI.GetEffectOfDeal`
returns the MM suggested prices after its older values (positions 15-17).

The main table (`KPUI_MainInfo`) gets an MM column built in Lua (`GetMMColumn` in
`kpui_tradinghouse_controls.lua`), left of ATT, so the frozen XML is unchanged. The
per-quality rows, raw production rows, crafting-component rows, and the graph remain
TTC/ATT only.

## Main modules

### Trading-house modules

`KelaPadUIEnhanced.txt` loads these after the trading history, in this order:

- `kpui_tradinghouse_shared.lua`: shared colours, state, item-link and tooltip cleanup
  helpers, exported on `KelaPadUI.TradingHouse`.
- `kpui_tradinghouse_hooks.lua`: `KelaPadUI.SetupCraftingStation()` and
  `KelaPadUI.SetupTradingHouse()`, including the copied confirmation dialogs and the
  history writes.
- `kpui_tradinghouse_tooltips.lua`: the `KelaPadUI.TooltipLayouts.Layout*` functions
  for the trading, smithing creation, and smithing result tooltips (kept off `ZO_Tooltip`).
- `kpui_tradinghouse_data.lua`: TTC, ATT, and MM price, sales, deal-rating, and guild helpers.
- `kpui_tradinghouse_controls.lua`: the custom `KPUI_*` control initialization functions
  used by `kpui_tradinghouse_gamepad.xml`.

Together they hook the guild-store search filtering, add the known-item filter and
the price-effect/deal rating, add TTC/ATT tooltips to the guild store, bank, vendors,
and crafting stations, add the ATT and guild statistics, listing, quality, production,
and crafting-component rows, and track buying, listing, and removal history through
the copied confirmation dialogs. Core dialog text and narration stay ZOS-owned.

#### Confirmation dialogs

Copies of `TRADING_HOUSE_CONFIRM_BUY_ITEM`, `TRADING_HOUSE_CONFIRM_SELL_ITEM`, and
`TRADING_HOUSE_CONFIRM_REMOVE_LISTING` are kept because their confirm actions call C
API functions that cannot be hooked for history updates. The copies mirror the
current core fields; the sell callback uses the four-argument `RequestPostItemOnTradingHouse`.

`ZO_GamepadTradingHouse_Dialogs_DisplayConfirmationDialog` stays core-owned, so
`mainTextParams`, `mainTextNarrationParams`, display quality, and icon handling stay
intact. Core's `TRADING_HOUSE_CONFIRM_BUY_GUILD_SPECIFIC_ITEM` and
`TRADING_HOUSE_DISPLAY_ERROR` dialogs are not copied, and guild-specific-store
purchases are not added to buying history: core's guild-specific item data has no
unique item ID to key a row.

No dialog hooks are installed for these dialogs. The buy callback reads `uniqueId`,
`itemName`, `price`, `pricePerUnit`, `listingIndex`, and `displayQuality` from the
dialog data, which core does not provide. Buying history is therefore inactive until
that data is supplied from a dialog-owned `setup` function. Do not add a global
`ZO_Dialogs_ShowDialog` or `ZO_Dialogs_ShowGamepadDialog` hook for it; see "Gamepad
dialog callstack pitfall" in `docs/MAINTENANCE.md`.

### `kpui_features/tradinghouse/kpui_trading_history.lua`

- Owns the current server's `buyingData` and `listingData`, exposed as
  `KelaPadUI.TradingHouse.buyingData` and `.listingData` (see "Saved data per server"
  in `docs/DEVELOPMENT_NOTES.md`).
- Tracks purchased items and player listings.
- Reconstructs sales from ATT when available, and records sold and recalled results.
- Builds `KelaPadUI.ATTGuildStat`, the guild and category statistics the tooltip uses
  when ATT is available.
- Runs retention cleanup in `KelaPadUI.InitializeTradingHistory()`.

### `KelaPadUI.SetupCraftingStation()`

Adds the same price and component data to crafting-station tooltips when the master
setting is on and at least one provider is loaded. ATT crafting-component rows need ATT.

The custom tooltip controls are reset when the embedded creation scene hides.
Provisioner recipe mode is embedded in the alchemy Recipes view through
`GAMEPAD_PROVISIONER_CREATION_SCENE`, so the root provisioner scene is not a reliable
cleanup point. `RefreshRecipeDetails(nil)` is the teardown path and must not re-anchor
the ingredients bar or result tooltip. Smithing creation uses
`GAMEPAD_SMITHING_CREATION_SCENE` for the same cleanup.

CraftStore is not part of this path: its provisioning code only adjusts the keyboard
`ZO_ProvisionerTopLevel*` controls, not the gamepad provisioner hooks.

## Settings

| ID | Purpose |
| --- | --- |
| `7501` | Master trading-interface toggle. Enabled when TTC, ATT, or Master Merchant is installed. |
| `7502` | ATT analysis period in days, range 1-30, default 15. Visible only with ATT. |
| `7504` | Guild-store tooltips. |
| `7505` | Bank tooltips. |
| `7506` | Vendor and store tooltips. |
| `7507` | Crafting tooltips. |
| `7508` | Guild statistics module. Visible only with ATT. |
| `7509` | ATT price information module. Visible only with ATT. |
| `7510` | Player listing rows. |
| `7511` | Quality and price comparison rows. |
| `7512` | Production and result rows. |
| `7513` | Crafting-component rows. Visible only with ATT. |

Trading settings use the `7500`-`7599` block. The unused ID `7503` is free for a
future trading setting; remove it from `KELA_LEGACY_SETTING_IDS` first.

Sub-options show only when the master setting is on and at least one tooltip surface
is enabled. `gamepadHasEnabledDependencies` refreshes the list so dependent controls
appear or disappear immediately.

## Search behavior

The guild-store search uses the normal ESO pagination:

- `FilterScrollList` (hooked in `kpui_tradinghouse_hooks.lua`) walks
  `TRADING_HOUSE_SEARCH:GetNumItemsOnPage()` and applies the known-item filter and the
  price-effect filter to the current page.
- `RefreshPagingControls` keeps the page buttons, the page number, and the filtered
  result count. Pages are not combined.
- Left and right trigger keybinds page through results. The preview keybind stays
  available through the core visibility callback.
- After a successful purchase, the purchased item is removed from the current result
  list, and the core response handler refreshes the page.

The search header shows the current known-item mode and the current price-effect selection.

## History storage and retention

Trading history lives in the `KelaPadUIEnhanced_SV` saved variable, per server:

| Table | Contents |
| --- | --- |
| `KelaPadUIEnhanced_SV.servers[world].buyingData.buyingTable` | Purchases, keyed by item unique ID. |
| `KelaPadUIEnhanced_SV.servers[world].listingData.listingTable` | Listings, keyed by listing timestamp. |
| `KelaPadUIEnhanced_SV.servers[world].listingData.guildsTable` | Known guild names and listing state. |

- Buying and listing history are each kept for 30 days.
- Cleanup runs in `KelaPadUI.InitializeTradingHistory()`.
- ATT sales mark listings as sold or recalled and rebuild the guild statistics.

Do not store history in new top-level saved variables. Keeping it under
`KelaPadUIEnhanced_SV.servers[world]` keeps it per server, as the other per-server data is.

## Guild statistics

`KelaPadUI.RequestGuildATTStatUpdate()` schedules a rebuild of `KelaPadUI.ATTGuildStat`
from ATT sales whose timestamps fall inside the configured analysis period. Sales are
grouped by:

- trade category, using the `KELA_TRADE_CATEGORY_*` constants and
  `ITEM_TYPE_TO_CATEGORY_MAP` (both in `kpui_trading_history.lua`);
- guild name;
- total price and quantity.

The tooltip reads this table for the guild-stat rows. If ATT's sales tables are not
available yet, the update returns false and the setup retry handles it later.

## Testing checklist

Last full pass: 2026-10-21, covering bank and trader tooltips, other-quality rows, ATT
graphs, listing rows, and crafting-component rows, with `LibItemLink` present and
absent, and with TTC-only, ATT-only, both-provider, and no-provider setups.

Repeat these with TTC only, ATT only, both providers, and neither provider installed:

- Open the guild store. Confirm the known-item filter cycles, and the result count and
  page number update.
- Confirm the known-item filter treats books, recipes, set pieces, owned collectibles,
  and locked combination fragments correctly.
- Confirm the price-effect/deal filter cycles and does not hide the page controls.
- Buy an item. Confirm it disappears from the current page, appears in buying history,
  and survives a reload. For armor and weapons, confirm the purchase note shows the
  item quality without a Lua error.
- List an item, then confirm it appears in listing history.
- Check a sold and a recalled listing when ATT data is available.
- Open the bank, a vendor, a crafting station, and the guild store. Confirm the enabled
  tooltip sections appear.
- Repeatedly open and close alchemy Recipes and a normal cooking station, then check
  `interface.log` or LibDebugLogger for new `Too many anchors processed` warnings.
- Hover an armor, weapon, or glyph in the bank and guild store. Confirm the other-quality
  rows appear without a Lua error when LibItemLink is installed, and are skipped cleanly when it is absent.
- With TTC only, confirm TTC prices and ratings appear, ATT rows show `N/A`, and no ATT
  graph or guild-stat section is created.
- With ATT only, confirm ATT prices and ratings appear, TTC and average rows show `N/A`,
  and the ATT graph and guild statistics work.
- With both, confirm the average recommendation appears when both providers have data,
  and falls back to the available provider otherwise.
- With ATT installed, change the ATT analysis period and confirm the guild-stat period changes.
- Disable each tooltip module and confirm only that section disappears.
- Remove both providers, reload, and confirm the trading rows are hidden, the master
  checkbox is disabled, and there are no Lua errors. Reinstall one and confirm trading
  works again after a reload without touching the setting.

## Known deferred work

See `TODO.md` for the open trading-house work: splitting the large gamepad module, and
replacing custom `KPUI_*` controls and XML with supported core hooks or templates where
feasible. Ongoing maintenance:

- re-test all price, sales, category, and graph data after each ESO update;
- keep the ATT graph child creation under review if ATT adds a supported extension point;
- replace other core overrides only where a supported hook exists.

The one-page search experiment is not in the code. If it is ever reintroduced, make it
an explicit opt-in feature with its own tested search path, and allocate a new ID from
the trading block (the audit rejects any ID listed in `KELA_RETIRED_SETTING_IDS`).
