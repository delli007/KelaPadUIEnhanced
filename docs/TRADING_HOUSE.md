# Trading house

How the trading features work, what they store, and what to check after a game update. The setting
ids are in `docs/SETTINGS.md`.

## Price providers

Tamriel Trade Centre (TTC), Arkadius Trade Tools (ATT) and Master Merchant (MM) are all optional.
`KelaPadUI_OnLoaded()` starts the trading features when at least one is loaded and the master
setting (`7501`) is on. The saved setting is never forced off, so a provider installed later works
after a reload.

- One provider with a price gives the recommended price and the deal rating; two or three give
  their average. A provider without data shows `N/A`.
- `KelaPadUI.GetItemPrices(itemLink)` returns `{ TTC, ATT, MM, hasPrice }`. Each provider has the
  same fields, with 0 for a number it does not have.
- `KelaPadUI.GetDeal(prices, data, scene, stackCount)` returns the recommended price, where it came
  from, and the deal rating.
- `KelaPadUI.GetPriceSummary` makes the item tooltip's price lines from `PRICE_PROVIDERS`: a new
  source there is one more entry.
- MM is read with `MasterMerchant:GetTooltipStats(link, true, false)` under `pcall`. Its price range
  exists only when MM has cached the item's graph.
- The sales graph, guild statistics, guild colors and crafting parts need ATT. The other-quality,
  product and crafting-part rows show only TTC and ATT.
- The other-quality rows also need the optional `LibItemLink`, and are left out without it.

## Modules

All in `kpui_features/tradinghouse/`:

- `kpui_trading_history.lua`: purchases, listings and guild statistics (below).
- `kpui_tradinghouse_shared.lua`: helpers on `KelaPadUI.TradingHouse`. `AddPriceSections` adds the
  part every price tooltip shares: price table, graph, purchase note, listings, other qualities.
  `UseControl` and `HideControls` keep a set of custom controls for each surface: trading, source,
  result, creation, enchanting, alchemy, provisioner.
- `kpui_tradinghouse_controls.lua`: the tables. `TABLES` lists each kind's columns and what fills it,
  `CreateTable(kind, tooltip)` builds one, and `control:Fill(...)` shows its data. A new column or
  table is an entry there.
- `kpui_tradinghouse_data.lua`: prices, sales and deal ratings.
- `kpui_tradinghouse_tooltips.lua`: `LayoutTradingTooltip` (guild store, bank, vendors, extraction),
  `LayoutSmithingTradingTooltip` (improvement) and `LayoutStationPrices` (the other stations).
- `kpui_tradinghouse_hooks.lua`: `SetupTradingHouse` and `SetupCraftingStation`. `ShowPrices` shows
  the tooltip beside the game's own. This file loads last: it takes functions from the others when
  it loads.

### Pitfalls

- **Station tooltips:** the template sets the price tooltip up, so never initialize it again. It would
  share the game's text pools, and each price refresh would empty the game's item tooltip.
- **Provisioning cleanup:** recipe mode is also part of the alchemy station, where the root
  provisioner scene never shows. Clean up on `GAMEPAD_PROVISIONER_CREATION_SCENE`.
  `RefreshRecipeDetails(nil)` closes the screen and must not re-anchor anything.
- **Search results:** the filters work on the current page only; pages are not combined.
- **Confirmation dialogs:** the buy, sell and remove-listing dialogs are copies of the game's,
  because their buttons call game functions that cannot be hooked to update the history. Compare
  them with the game's after an update. The text and narration stay the game's own.
- **Purchase history records nothing yet:** the buy dialog reads `uniqueId`, `itemName`, `price`,
  `pricePerUnit`, `listingIndex` and `displayQuality` from its data, which the game does not provide.
  The dialog's own `setup` would have to supply them; do not hook a dialog show function for it
  (`docs/DEVELOPMENT_NOTES.md`). Guild-specific items have no unique id at all.

## History

Saved per server in `KelaPadUIEnhanced_SV.servers[world]` and kept for 30 days:

- `buyingData.buyingTable`: purchases by the item's unique id.
- `listingData.listingTable`: listings by time. Removing one marks it recalled; an ATT sale marks it
  sold.

`KelaPadUI.ATTGuildStat` holds price and quantity by trade category and guild, for the sales in the
analysis period (`7502`). It is not saved: it is built from ATT at login, and again when the period
changes.

## In-game checks

Repeat with TTC only, ATT only, a mix, and no provider:

- **Guild store:** both stick filters and the result count; the deal rating; buying, listing and
  removing an item. A new listing starts at the recommended price.
- **Tooltips:** guild store, bank, guild bank, vendors and every crafting station. Hover a weapon, a
  glyph, a stack, a recipe and a master writ, with and without LibItemLink.
- **Improvement:** the right stick switches both tooltips.
- **Listings:** a sold and a recalled one show in the tooltip after a reload.
- **Settings:** each tooltip section turns off alone; a new analysis period changes the guild
  statistics.
- **Alchemy recipes and a cooking station,** opened and closed several times: no
  `Too many anchors processed` in the log.
- **No provider:** no trading rows, the master setting is greyed out, and no errors.
