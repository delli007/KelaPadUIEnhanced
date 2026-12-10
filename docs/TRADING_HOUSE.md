# KelaPadUI Enhanced Trading House

This document covers the trading-house modules, their dependencies, stored
history, settings, and the areas that need re-testing after an ESO update.

## Dependencies and startup gate

Trading features use any of these optional data providers:

- `Tamriel Trade Centre` (TTC) for TTC price data;
- `Arkadius Trade Tools` (ATT) for ATT sales data and guild colors;
- `Master Merchant` (MM) for its sales average (and price range when it has
  cached the item's graph).

`KelaPadUI_OnLoaded()` checks for at least one provider and the master setting:

```lua
local hasTradingProvider = TamrielTradeCentre ~= nil or ArkadiusTradeTools ~= nil or MasterMerchant ~= nil
if hasTradingProvider and IsFeatureEnabled(KELA_SETTING_PANEL_TRADE_ENABLED) then
    KelaInitializeTradingHistory()
    KelaSetupTradingHouse()
    KelaSetupCraftingStation()
end
```

TTC-only, ATT-only, and MM-only modes are supported. The trading settings panel enables
the master checkbox when at least one provider is installed, and hides the
trading rows (and provider-specific rows) when their provider is absent. The
saved value is never forced off, so installing a provider later turns trading
back on after a `/reload`. The master toggle is reload-gated.

The other-quality price rows need valid item links for each quality. They use
the optional `LibItemLink` library to build those links; the call is guarded, and
the rows are skipped when the library is not installed. `LibItemLink` is listed
in `OptionalDependsOn` so it loads before KelaPadUI Enhanced when present.

When only one provider has a price, that provider supplies the recommended
price and deal rating. When two or three do, the recommended price is their
average (`Combine` in `KelaGetEffectOfDeal`). Table columns for a provider
without data show `N/A`.
ATT-only features such as the sales graph and guild statistics require ATT; with
TTC only, they are hidden and the core guild-selection dialog remains in use.
The `KPUI_Graph` control is a plain custom template that creates an ATT graph
child at runtime only when ATT is present, so the XML does not depend on ATT's
templates at load time.

### Price providers

The item tooltip reads prices through `PRICE_PROVIDERS` in `kpui_tradinghouse_data.lua`
(`KelaGetPriceSummary`): TTC, Master Merchant (MM), and ATT each return the same
shape, so a new source is one more entry. The tooltip's first line holds the
base-game value and the recommended price; each provider gets a line below it.

Master Merchant is read through `GetMasterMerchantStats`, which calls
`MasterMerchant:GetTooltipStats(link, true, false)` (the call LibPrice makes;
`itemStats` is an alias of it). It returns `avgPrice`, `numSales`, `numItems`
and, when Master Merchant has cached the graph, `graphInfo.low` / `.high`. Its
`numDays` is the age of the oldest sale in the whole history, so it is not shown.

The guild-store tables use `KelaGetPriceInfoTTCATT`, which returns the TTC and
ATT tables as before plus a fifth value (any provider has a price). The Master
Merchant table rides on both as `.Providers.MM`, so the many call sites that
pass TTC and ATT along need no new argument. `KelaGetEffectOfDeal` returns the
Master Merchant suggested prices after its old values (positions 15-17).

The main table (`KPUI_MainInfo`) gets an MM column built in Lua
(`GetMMColumn` in `kpui_tradinghouse_controls.lua`), left of ATT, so the frozen
XML is unchanged. The per-quality rows, raw production rows, crafting-component
rows, and the graph are still TTC/ATT only.

## Main modules

### Trading-house modules

The former `kpui_tradinghouse_gamepad.lua` is split into five load-ordered
modules. `KelaPadUIEnhanced.txt` loads them in this order after the trading history:

- `kpui_tradinghouse_shared.lua` - shared colors, state, item-link and tooltip
  cleanup helpers. The helpers stay file-local and are exposed through the
  `KPUI_TRADINGHOUSE` table for the other modules.
- `kpui_tradinghouse_hooks.lua` - `KelaSetupCraftingStation()` and
  `KelaSetupTradingHouse()`, including the copied confirmation dialogs and
  history writes.
- `kpui_tradinghouse_tooltips.lua` - the `KelaPadUI.TooltipLayouts.Layout*`
  functions (kept off the game's `ZO_Tooltip` class) for the trading, smithing
  creation and smithing result tooltips.
- `kpui_tradinghouse_data.lua` - TTC/ATT price, sales, deal-rating, and guild
  information helpers.
- `kpui_tradinghouse_controls.lua` - the custom `KPUI_*` control initialization
  functions used by `kpui_tradinghouse_gamepad.xml`.

Together these modules:

- Replace or hook the gamepad trading-house search-result filtering.
- Add the known-item filter and price-effect/deal rating.
- Add TTC/ATT-enhanced tooltips in the guild store, bank, vendors, and crafting
  stations.
- Add ATT statistics, guild statistics, listing rows, quality rows, production
  rows, and crafting-component rows to tooltips.
- Track buying, listing, and removal history through the copied confirmation
  dialogs; core dialog text and narration remain ZOS-owned.
- Restore normal paginated search behavior; the old one-page search experiment
  was removed.

#### Confirmation dialogs

KelaPadUI Enhanced keeps copies of `TRADING_HOUSE_CONFIRM_BUY_ITEM`,
`TRADING_HOUSE_CONFIRM_SELL_ITEM`, and `TRADING_HOUSE_CONFIRM_REMOVE_LISTING`
because their confirmation actions call C API functions that cannot be hooked
for history updates. The copies mirror the current core fields, and the sell
callback uses the current four-argument `RequestPostItemOnTradingHouse`
signature.

`ZO_GamepadTradingHouse_Dialogs_DisplayConfirmationDialog` remains core-owned,
so `mainTextParams`, `mainTextNarrationParams`, display quality, and icon
handling stay intact. Core's `TRADING_HOUSE_CONFIRM_BUY_GUILD_SPECIFIC_ITEM` and
`TRADING_HOUSE_DISPLAY_ERROR` dialogs are not copied; guild-specific-store
purchases are not added to Kela buying history. This is intentional: the core
guild-specific item data has no item unique ID to key a history row.

No dialog hooks are installed for these dialogs. The confirmation data that the
history callbacks need (`uniqueId`, `itemName`, `pricePerUnit`,
`displayQuality`, `timeRemaining`) is not provided by core, so buying history is
currently inactive until that decoration is restored from a dialog-owned
`setup` function. Do not reintroduce a global `ZO_Dialogs_ShowDialog` /
`ZO_Dialogs_ShowGamepadDialog` hook for it; see the dialog callstack pitfall in
`docs/MAINTENANCE.md`.

### `kpui_features/tradinghouse/kpui_trading_history.lua`

- Owns the current server's `buyingData` and `listingData` (see "Saved data per server" in
  `docs/DEVELOPMENT_NOTES.md`).
- Tracks purchased items and player listings.
- Reconstructs sales from ATT when available and records sold/recalled results.
- Builds `KelaPadUI.ATTGuildStat`, the guild/category statistics used by the tooltip when ATT is available.
- Runs retention cleanup when trading history is initialized.

### `KelaSetupCraftingStation()`

Adds the same price and component data to crafting-station tooltips when the
trading master setting is enabled and at least one provider is available. ATT
crafting-component rows require ATT.

The custom tooltip controls are reset when the embedded creation scene hides.
Provisioner recipe mode is embedded in the alchemy Recipes view through
`GAMEPAD_PROVISIONER_CREATION_SCENE`, so the root provisioner scene is not a
reliable cleanup point. `RefreshRecipeDetails(nil)` is the teardown path and
must not re-anchor the ingredients bar or result tooltip. Smithing creation
uses `GAMEPAD_SMITHING_CREATION_SCENE` for the same cleanup.

CraftStore is not part of this path: its provisioning code only adjusts the
keyboard `ZO_ProvisionerTopLevel*` controls, not the gamepad provisioner hooks.

## Settings

| ID | Purpose |
| --- | --- |
| `7501` | Master trading-interface toggle. Disabled without TTC or ATT. |
| `7502` | ATT analysis period in days, range 1-30, default 15. Visible only with ATT. |
| `7504` | Guild-store tooltips. |
| `7505` | Bank tooltips. |
| `7506` | Vendor/store tooltips. |
| `7507` | Crafting tooltips. |
| `7508` | Guild statistics module. Visible only with ATT. |
| `7509` | ATT price information module. Visible only with ATT. |
| `7510` | Player listing rows. |
| `7511` | Quality/price comparison rows. |
| `7512` | Production/result rows. |
| `7513` | Crafting-component rows. Visible only with ATT. |

Trading settings use the `7500`-`7599` block. The unused ID `7503` is free for a
future trading setting; remove it from `KELA_LEGACY_SETTING_IDS` first.

Most sub-options are visible only when the master setting is on and at least one
tooltip surface is enabled. `gamepadHasEnabledDependencies` refreshes the list so
dependent controls appear or disappear immediately.

## Search behavior

The current guild-store search uses the normal ESO pagination:

- `FilterScrollList` walks `TRADING_HOUSE_SEARCH:GetNumItemsOnPage()` and applies
  the known-item filter and price-effect filter to the current page.
- `RefreshPagingControls` preserves the page buttons, page number, and the
  filtered-result count. It does not combine pages.
- Left/right trigger keybinds page through results.
- The preview keybind remains available through the core visibility callback.
- The previous item is removed from the current result list after a successful
  purchase, and the core response handler refreshes the page.

Search tooltip/header controls show the current known-item mode and the current
price-effect selection.

## History storage and retention

Trading history lives in the existing `KelaPadUIEnhanced_SV` file:

| Table | Contents |
| --- | --- |
| `KelaPadUIEnhanced_SV.servers[world].buyingData.buyingTable` | Purchases keyed by item unique ID. |
| `KelaPadUIEnhanced_SV.servers[world].listingData.listingTable` | Listings keyed by listing timestamp. |
| `KelaPadUIEnhanced_SV.servers[world].listingData.guildsTable` | Known guild names and listing state. |

- Buying history is retained for 30 days.
- Listing history is retained for 30 days.
- Cleanup runs in `KelaInitializeTradingHistory()`.
- ATT sales are used to mark listings as sold/recalled and to rebuild guild
  statistics.

Do not store history in new top-level saved variables. Keeping it under
`KelaPadUIEnhanced_SV` keeps everything in the add-on's one saved-variables table.

## Guild statistics

`KelaPadUI.RequestGuildATTStatUpdate()` schedules a rebuild of `KelaPadUI.ATTGuildStat` from ATT sales whose
timestamps fall inside the configured analysis period. Sales are grouped by:

- trade category, using the `KELA_TRADE_CATEGORY_*` constants and
  `ITEM_TYPE_TO_CATEGORY_MAP`;
- guild name;
- total price and quantity.

The tooltip reads this table for guild-stat rows. If ATT sales tables are not
available yet, the update returns false and the setup retry handles it later.

## Testing checklist

Validated on 2026-10-21: bank and trader tooltips, other-quality rows, ATT
graphs, listing rows, and crafting-component rows with `LibItemLink` present
and absent, plus TTC-only, ATT-only, both-provider, and no-provider setups.

Test the same flows with TTC only, ATT only, both providers, and neither
provider installed:

- Open the guild store and confirm the known-item filter cycles and the result
  count/page number update.
- Confirm the known-item filter treats books, recipes, set pieces, owned
  collectibles, and locked combination fragments correctly.
- Confirm the price-effect/deal filter cycles and does not hide the page
  controls.
- Buy an item and confirm it disappears from the current page, appears in buying
  history, and survives a reload. For armor and weapons, confirm the purchase
  note shows the item quality without a Lua error.
- List an item, then confirm it appears in listing history.
- Check a sold and a recalled listing when ATT data is available.
- Open the bank, a vendor, a crafting station, and the guild store and confirm
  the enabled tooltip sections appear.
- Repeatedly open and close alchemy Recipes and a normal cooking station, then
  check `interface.log`/`LibDebugLogger` for new `Too many anchors processed`
  warnings.
- Hover an armor, weapon, or glyph in the bank and guild store and confirm the
  other-quality rows appear without a Lua error when LibItemLink is installed;
  confirm they are skipped cleanly when it is absent.
- With TTC only, confirm TTC prices and ratings appear, ATT rows show `N/A`, and
  no ATT graph or guild-stat section is created.
- With ATT only, confirm ATT prices and ratings appear, TTC and average rows show
  `N/A`, and the ATT graph and guild statistics work.
- With both, confirm the average recommendation appears when both providers have
  data and falls back to the available provider otherwise.
- Change the ATT analysis period when ATT is installed and confirm the
  guild-stat period changes.
- Disable each tooltip module and confirm only that section disappears.
- Remove both providers, reload, and confirm the trading rows are hidden, the
  master checkbox is disabled, and there are no Lua errors. Reinstall one and
  confirm trading works again after a reload without touching the setting.

## Known deferred work

See `TODO.md` for the open trading-house work: splitting the large
gamepad module and replacing custom `KPUI_*` controls/XML with supported core
hooks or templates where feasible. The `KPUI_*` XML templates are
bespoke gamepad tooltip layouts. `KPUI_Graph` no longer inherits an ATT template:
it creates an ATT graph child at runtime only when ATT is present. Ongoing
maintenance also includes:

- re-testing all price, sales, category, and graph data after each ESO update;
- keeping the ATT graph child creation under review if ATT adds a supported
  extension point;
- replacing other core overrides only where a supported hook exists.

The old one-page search code was removed rather than repaired. If it is ever
reintroduced, design it as an explicit opt-in feature with its own tested search
path and allocate a new ID from the trading block; the audit rejects any ID
listed in `KELA_RETIRED_SETTING_IDS`.
