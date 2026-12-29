-- KelaPadUI custom trading-house tooltip controls (KPUI_* templates).
-- Each fills its rows, then returns its footer for the next control to go below.

local KelaPadUI = KelaPadUI

local TradingHouse = KelaPadUI.TradingHouse
local colors = KelaPadUI.Const.Colors
local PlaceBelow = TradingHouse.PlaceBelow
local FormatNumber = KelaPadUI.LocalizedFormatNumber

-- Sets the text of a control's children by name.
local function SetTexts(control, texts)
	for name, text in pairs(texts) do
		control:GetNamedChild(name):SetText(text)
	end
end

-- The row control of this name, created on first use.
local function GetRow(control, template, name)
	return GetControl(control:GetName()..name) or CreateControlFromVirtual("$(parent)"..name, control, template)
end

local function HideRow(control, name)
	local row = GetControl(control:GetName()..name)
	if row then
		row:SetHidden(true)
	end
end

-- Shows a row below another control at the row's own width.
local function PlaceRow(row, lastControl)
	row:ClearAnchors()
	row:SetAnchor(TOPLEFT, lastControl, BOTTOMLEFT)
	row:SetHidden(false)
	return row
end

-- Hides the numbered rows after the last one in use.
local function HideRowsAfter(control, count)
	local index = count + 1
	local row = GetControl(control:GetName().."row"..index)
	while row do
		row:SetHidden(true)
		index = index + 1
		row = GetControl(control:GetName().."row"..index)
	end
end

function KelaPadUI.ItemTypeGuildStatOnInitialize(control)
	control.SetItemTypeGuildStat = function(itemTradeCategory, lastControl)
		local header = PlaceBelow(control:GetNamedChild("Header"), lastControl)
		SetTexts(header, {
			StatGuild = GetString(KELA_TRADING_TRADING_GUILD),
			QuantityGuild = GetString(KELA_TRADING_TRADING_QUANTITY),
			PriceGuild = GetString(KELA_TRADING_PRICE_TITLE),
			ValueGuild = GetString(KELA_TRADING_TRADING_PROFIT_COEF),
		})
		lastControl = header:GetNamedChild("Divider")

		-- One entry per guild, sorted by the profit ratio.
		local guilds = {}
		for guildName, stat in pairs(KelaPadUI.ATTGuildStat[itemTradeCategory]) do
			guilds[#guilds + 1] = { name = guildName, price = stat["price"], quantity = stat["quantity"], ratio = 1 - 100 / (stat["price"] / stat["quantity"]) }
		end
		table.sort(guilds, function(a, b)
			if a.ratio == b.ratio then
				return a.name < b.name
			end
			return a.ratio > b.ratio
		end)
		for index, guild in ipairs(guilds) do
			lastControl = PlaceBelow(GetRow(control, "KPUI_ItemTypeGuildStatRow", "row"..index), lastControl)
			SetTexts(lastControl, {
				StatGuild = TradingHouse.GetGuildColor(guild.name):Colorize(guild.name),
				QuantityGuild = guild.quantity,
				PriceGuild = guild.price,
				ValueGuild = FormatNumber(guild.ratio, 3),
			})
		end
		HideRowsAfter(control, #guilds)
		return PlaceBelow(control:GetNamedChild("Footer"), lastControl)
	end
end

-- The footer holds the recommended-price row and an optional per-lot or
-- per-writ row. Its XML height is a placeholder, so the real height is set
-- from the rows shown and following sections never overlap. The XML's big
-- 1-5 rating number is hidden; the named rating sits under the item title.
local function SetupFooterLayout(footer)
	if footer.kelaLayoutReady then return end
	footer.kelaLayoutReady = true
	local divider = footer:GetNamedChild("Divider")
	divider:ClearAnchors()
	divider:SetAnchor(TOPLEFT, footer, TOPLEFT)
	divider:SetAnchor(TOPRIGHT, footer, TOPRIGHT)
	local number = footer:GetNamedChild("EffectOfDeal")
	number:SetDimensions(0, 0)
	number:SetHidden(true)
end

local function LayoutFooterRows(footer, hasSecondRow)
	local rows = hasSecondRow and 2 or 1
	footer:SetHeight(footer:GetNamedChild("Divider"):GetHeight() + rows * footer:GetNamedChild("Recomend"):GetFontHeight())
end

-- Master Merchant gets a column of its own in the main table, built here so
-- the frozen XML needs no change: a label to the left of ATT, with the label
-- that used to end at ATT now ending at it. `follower` is the sibling anchored
-- to the left of ATT (the row's "Stat", or the footer's "AVG" at -10).
local MM_COLUMN_WIDTH = 80

local function GetMMColumn(container, follower, followerOffsetX)
	local label = container:GetNamedChild("MM")
	if not label then
		local att = container:GetNamedChild("ATT")
		label = CreateControl(container:GetName() .. "MM", container, CT_LABEL)
		label:SetFont(att:GetFont())
		label:SetHorizontalAlignment(TEXT_ALIGN_RIGHT)
		label:SetVerticalAlignment(TEXT_ALIGN_CENTER)
		label:SetWrapMode(TEXT_WRAP_MODE_ELLIPSIS)
		label:SetWidth(MM_COLUMN_WIDTH)
		label:SetAnchor(TOPRIGHT, att, TOPLEFT, 0, 0)
		local nextLabel = container:GetNamedChild(follower)
		nextLabel:ClearAnchors()
		if follower == "Stat" then
			nextLabel:SetAnchor(LEFT)
		end
		nextLabel:SetAnchor(TOPRIGHT, label, TOPLEFT, followerOffsetX or 0, 0)
	end
	return label
end

function KelaPadUI.MainInfoOnInitialize(control)
	control.SetItemInfo = function(prices, currentScene, selectedData, stackCount)
		local ttc, att, mm = prices.TTC, prices.ATT, prices.MM
		local isMasterWrit = att.Vouchers ~= 0

		local function Format(provider, value)
			-- A Master Merchant figure of 0 is a value it does not have.
			if not provider.Available or (provider == mm and value == 0) then
				return "N/A"
			end
			return FormatNumber(value)
		end
		local function SetMM(row, text)
			if mm.Available then
				local label = GetMMColumn(row, "Stat")
				label:SetColor(ZO_SELECTED_TEXT:UnpackRGBA())
				label:SetText(text)
			end
		end

		local header = control:GetNamedChild("Header")
		SetTexts(header, {
			Stat = GetString(KELA_TRADING_INDICATOR_SALES_OFFERS),
			ATT = colors.COLOR_ATT:Colorize("ATT"),
			TTC = colors.COLOR_TTC:Colorize("TTC"),
		})
		SetMM(header, colors.COLOR_MM:Colorize("MM"))
		local lastControl = header

		-- A row with each provider's value of a field; attText and otherText replace it.
		local function AddRow(name, label, field, attText, otherText)
			local row = PlaceRow(GetRow(control, "KPUI_MainRow", name), lastControl)
			SetTexts(row, {
				Stat = GetString(label),
				ATT = attText or Format(att, att[field]),
				TTC = otherText or Format(ttc, ttc[field]),
			})
			SetMM(row, otherText or Format(mm, mm[field]))
			lastControl = row
		end

		if stackCount > 1 or isMasterWrit then
			AddRow("rowEntryCount", KELA_TRADING_ENTRYCOUNT, "EntryCount")
		else
			HideRow(control, "rowEntryCount")
		end
		AddRow("rowAmountCount", isMasterWrit and KELA_TRADING_VOUCHERSCOUNT or KELA_TRADING_AMOUNTCOUNT, "AmountCount")
		AddRow("rowMin", KELA_TRADING_MINPRICE, "Min")
		AddRow("rowMax", KELA_TRADING_MAXPRICE, "Max")
		if isMasterWrit then
			AddRow("rowVoucherPrice", KELA_TRADING_VOUCHERPRICE, "Avg", nil, "N/A")
			AddRow("rowAvg", KELA_TRADING_AVGPRICE_MASTERWRIT, "Avg", Format(att, att.Avg * att.Vouchers))
		else
			HideRow(control, "rowVoucherPrice")
			AddRow("rowAvg", KELA_TRADING_AVGPRICE, "Avg")
		end

		local footer = PlaceBelow(control:GetNamedChild("Footer"), lastControl)
		SetupFooterLayout(footer)
		local deal = KelaPadUI.GetDeal(prices, selectedData, currentScene, stackCount)
		-- One row of recommended prices: for one, then for the stack or the writ (its labels end in "Stack").
		local function SetFooterRow(suffix, label, scale, average)
			for _, name in ipairs({ "Recomend", "ATT", "TTC", "AVG" }) do
				footer:GetNamedChild(name..suffix):SetHidden(false)
			end
			SetTexts(footer, {
				["Recomend"..suffix] = label,
				["ATT"..suffix] = colors.COLOR_ATT:Colorize(Format(att, deal.suggested.ATT * scale)),
				["TTC"..suffix] = colors.COLOR_TTC:Colorize(Format(ttc, deal.suggested.TTC * scale)),
				-- An average needs two sources with a price.
				["AVG"..suffix] = deal.count > 1 and FormatNumber(average).." ~" or "N/A",
			})
			if mm.Available then
				local label = suffix == "" and GetMMColumn(footer, "AVG", -10) or footer:GetNamedChild("MMStack")
				label:SetColor(colors.COLOR_MM:UnpackRGBA())
				label:SetText(Format(mm, deal.suggested.MM * scale))
				label:SetHidden(false)
			end
		end
		SetFooterRow("", GetString(KELA_TRADING_RECOMENDEDPRICE_SYSTEM), 1, deal.average)
		if mm.Available and not footer:GetNamedChild("MMStack") then
			local mmFooter = footer:GetNamedChild("MM")
			local label = CreateControl(footer:GetName() .. "MMStack", footer, CT_LABEL)
			label:SetFont(mmFooter:GetFont())
			label:SetHorizontalAlignment(TEXT_ALIGN_RIGHT)
			label:SetVerticalAlignment(TEXT_ALIGN_CENTER)
			label:SetWidth(MM_COLUMN_WIDTH)
			label:SetAnchor(TOPLEFT, mmFooter, BOTTOMLEFT, 0, 0)
		end
		local hasSecondRow = isMasterWrit or stackCount > 1
		if hasSecondRow then
			SetFooterRow("Stack", GetString(isMasterWrit and KELA_TRADING_TRADING_FORWRIT or KELA_TRADING_TRADING_FORLOT).."("..deal.scale..")", deal.scale, deal.price)
		else
			for _, name in ipairs({ "RecomendStack", "ATTStack", "TTCStack", "AVGStack", "MMStack" }) do
				local label = footer:GetNamedChild(name)
				if label then
					label:SetHidden(true)
				end
			end
		end
		LayoutFooterRows(footer, hasSecondRow)

		-- The buy dialog repeats the rating of the result it is for.
		local dealText
		if currentScene == "GAMEPAD_TRADING_HOUSE_BROWSE_RESULTS" and deal.rating then
			dealText = deal.color:Colorize(GetString("KELA_TRADING_RESUMEPRICEDIALOG", deal.rating))..deal.suffix
		end
		return footer, dealText
	end
end

-- Dot drawing for Kela's own ATT graphs: same placement as ATT's AddDot, but
-- the current TTC and ATT suggested prices are drawn as wider markers on
-- either side of "now". Set on each Kela graph instance only, so ATT's own
-- sales graph keeps its drawing.
local function KelaAddGraphDot(graph, x, y, color)
	local drawAreaWidth, drawAreaHeight = graph.drawArea:GetDimensions()
	local left = drawAreaWidth / (graph.maxX - graph.minX) * (x - graph.minX)
	local right = -(drawAreaWidth - left - 2)
	local top = drawAreaHeight / (graph.maxY - graph.minY) * (graph.maxY - y)
	local bottom = -(drawAreaHeight - top - 2)

	-- Serves as the index for the current surface
	graph.numDots = graph.numDots + 1
	if graph.numDots > graph.numSurfaces then
		graph.drawArea:AddSurface(0.25, 0.75, 0.25, 0.75)
		graph.numSurfaces = graph.numSurfaces + 1
	else
		graph.drawArea:SetSurfaceHidden(graph.numDots, false)
	end
	graph.drawArea:SetColor(graph.numDots, color:UnpackRGBA())

	graph.drawArea:SetPixelRoundingEnabled(false)
	if x == GetTimeStamp() then
		if color == colors.COLOR_TTC then
			left, right, top, bottom = left - 8, right + 2, top - 1, bottom + 2
			graph.drawArea:SetPixelRoundingEnabled(true)
		elseif color == colors.COLOR_ATT then
			left, right, top, bottom = left - 2, right + 8, top - 1, bottom + 2
			graph.drawArea:SetPixelRoundingEnabled(true)
		end
	end
	graph.drawArea:SetInsets(graph.numDots, left - 2, right + 2, top - 2, bottom + 2)
end

function KelaPadUI.GraphOnInitialize(control)
	-- Keep the XML independent of ATT: create the ATT graph child only when available.
	if ArkadiusTradeTools and ArkadiusTradeToolsSalesGraph then
		local graph = CreateControlFromVirtual("$(parent)ATTGraph", control, "ArkadiusTradeToolsSalesGraph")
		graph:SetAnchor(TOPLEFT, control, TOPLEFT, 0, 0)
		graph:SetAnchor(BOTTOMRIGHT, control, BOTTOMRIGHT, 0, 0)
		graph:SetDrawTier(DT_LOW)
		control.object = graph.object
		if control.object then control.object.AddDot = KelaAddGraphDot end
	end
	-- The guilds that sold the item, most sold first; one row of dashes when none did.
	control.SetGuildSalesInfo = function(att, stackCount, lastControl)
		stackCount = math.floor(stackCount)
		local isStack = stackCount > 1
		local hasSales = next(att.GuildsInfo) ~= nil
		local header = PlaceBelow(control:GetNamedChild("Header"), lastControl, -10)
		local averageText = GetString(KELA_TRADING_AVGPRICE_SHORT)
		SetTexts(header, {
			Stat = GetString(KELA_TRADING_TRADING_GUILD),
			AVG = averageText,
			AVGStack = averageText.." ("..(hasSales and stackCount or "-")..")",
			Value = GetString(KELA_TRADING_SOLD),
		})
		header:GetNamedChild("AVGStack"):SetHidden(not isStack)
		lastControl = header

		local count = 0
		local function AddRow(name, stackPrice, price, sold)
			count = count + 1
			lastControl = PlaceBelow(GetRow(control, "KPUI_GraphRow", "row"..count), lastControl)
			SetTexts(lastControl, { Stat = name, AVGStack = stackPrice, AVG = price, Value = sold })
			lastControl:GetNamedChild("AVGStack"):SetHidden(not isStack)
		end
		for guildName, sold in KelaPadUI.SortedPairs(att.GuildsInfo, function(t, a, b)
			if t[a] == t[b] then
				return a < b
			end
			return t[a] > t[b]
		end) do
			local price = math.floor(att.GuildsPrice[guildName])
			AddRow(TradingHouse.GetGuildColor(guildName):Colorize(guildName), FormatNumber(price * stackCount), FormatNumber(price), sold)
		end
		if not hasSales then
			AddRow("-", "-", "-", "-")
		end
		HideRowsAfter(control, count)
		return PlaceBelow(control:GetNamedChild("Footer"), lastControl)
	end
end

local MAX_PREVIOUS_LISTINGS = 5

function KelaPadUI.PreviousListingsOnInitialize(control)
	control.SetPreviousListings = function(listingItemsTable, lastControl)
		local header = PlaceBelow(control:GetNamedChild("Header"), lastControl)
		lastControl = header

		local count = 0
		local hasStack = false
		for listingTime, listing in KelaPadUI.SortedPairs(listingItemsTable, function(t, a, b) return a > b end) do
			count = count + 1
			-- How long it was listed, or has been until now.
			local period = listing["period"] or GetTimeStamp() - listingTime
			local periodText = period == 0 and "-" or zo_strformat(SI_TRADING_HOUSE_BROWSE_ITEM_REMAINING_TIME,
				ZO_FormatTime(period, TIME_FORMAT_STYLE_SHOW_LARGEST_UNIT, TIME_FORMAT_PRECISION_SECONDS, TIME_FORMAT_DIRECTION_DESCENDING))
			local price, stackCount = listing["desiredPrice"], listing["stackCount"]
			hasStack = hasStack or stackCount > 1
			lastControl = PlaceBelow(GetRow(control, "KPUI_PreviousListingsRow", "row"..count), lastControl)
			SetTexts(lastControl, {
				Guild = TradingHouse.GetGuildColor(listing["guildName"]):Colorize(listing["guildName"]),
				Result = KelaPadUI.ListingResultIcons[listing["result"]] or "",
				Period = KelaPadUI.TimeStampToDateTimeString(listingTime).." ("..periodText..")",
				PriceForOne = FormatNumber(price / stackCount),
				PriceForLot = stackCount > 1 and FormatNumber(price).." ("..stackCount..")" or "",
			})
			if count == MAX_PREVIOUS_LISTINGS then break end
		end
		HideRowsAfter(control, count)

		SetTexts(header, {
			Title = GetString(KELA_SETTING_TRADE_TOOLTIP_LISTINGS),
			TitleValue = " ",
			Guild = GetString(KELA_TRADING_TRADING_GUILD),
			Result = " ",
			Period = GetString(KELA_TRADING_PERIOD),
			PriceForOne = GetString(KELA_TRADING_PRICE_TITLE),
			PriceForLot = hasStack and GetString(KELA_TRADING_PRICEFORLOT) or "",
		})
		return PlaceBelow(control:GetNamedChild("Footer"), lastControl)
	end
end

-- The two price tables below list these providers, one after the other.
local TABLE_PROVIDERS =
{
	{ id = "ATT", name = colors.COLOR_ATT:Colorize("Arkadius Trade Tools") },
	{ id = "TTC", name = colors.COLOR_TTC:Colorize("Tamriel Trade Centre") },
}

local function SetPriceTableHeader(header)
	SetTexts(header, {
		TradeSystem = GetString(KELA_TRADING_TRADESYSTEM),
		PriceRec = GetString(KELA_TRADING_PRICEREC),
		PriceAvg = GetString(KELA_TRADING_PRICEAVG),
		AmountCount = GetString(KELA_TRADING_GOODUNIT),
		EntryCount = GetString(KELA_TRADING_LOTS),
	})
end

-- One provider's row in a price table; `color` is optional. Returns the row.
local function AddPriceTableRow(control, template, name, lastControl, providerName, info, color)
	local row = PlaceRow(GetRow(control, template, name), lastControl)
	local function Text(value)
		return color and color:Colorize(FormatNumber(value)) or FormatNumber(value)
	end
	SetTexts(row, {
		TradeSystem = providerName,
		PriceRec = Text(info.SuggestedPrice),
		PriceAvg = Text(info.Avg),
		AmountCount = Text(info.AmountCount),
		EntryCount = Text(info.EntryCount),
	})
	return row
end

function KelaPadUI.OtherQualityInfoOnInitialize(control)
	-- links: the item in its other qualities, [quality] = link. Also returns whether any has a price.
	control.SetOtherQualityPrices = function(itemLink, links, lastControl)
		-- What the item was before: its trait when it is transmuted, or its name when that differs.
		local normalLink = links[ITEM_QUALITY_NORMAL]
		local before = " "
		if normalLink and GetItemTraitInformationFromItemLink(itemLink) == ITEM_TRAIT_INFORMATION_RETRAITED then
			before = GetString(KELA_TRADING_BEFORETRANSMUTE)..GetString("SI_ITEMTRAITTYPE", (GetItemLinkTraitInfo(normalLink)))
		elseif normalLink and GetItemLinkName(itemLink) ~= GetItemLinkName(normalLink) then
			before = zo_strformat(SI_TOOLTIP_ITEM_NAME, GetItemLinkName(normalLink))
		end
		local header = PlaceBelow(control:GetNamedChild("Header"), lastControl)
		SetTexts(header, { Title = GetString(KELA_TRADING_INANOTHERQUALITY), TitleValue = colors.COLOR_POISON:Colorize(before) })
		local columnTitle = PlaceBelow(control:GetNamedChild("ColumnTitle"), header)
		SetPriceTableHeader(columnTitle)
		lastControl = columnTitle

		local pricesByQuality = {}
		for quality, link in pairs(links) do
			pricesByQuality[quality] = KelaPadUI.GetItemPrices(link)
		end
		local hasRows, hasStack = false, false
		for _, provider in ipairs(TABLE_PROVIDERS) do
			local providerName = provider.name
			for _, quality in ipairs(TradingHouse.ITEM_QUALITIES) do
				local name = "row"..provider.id..quality
				local info = pricesByQuality[quality] and pricesByQuality[quality][provider.id]
				if info and info.Avg ~= 0 then
					local color = GetItemQualityColor(GetItemLinkDisplayQuality(links[quality]))
					lastControl = AddPriceTableRow(control, "KPUI_OtherQualityInfoRow", name, lastControl, providerName, info, color)
					-- The number of lots says something only once a lot held more than one.
					hasStack = hasStack or info.AmountCount ~= info.EntryCount
					if not hasStack then
						SetTexts(lastControl, { EntryCount = "" })
					end
					hasRows = true
					providerName = " "
				else
					HideRow(control, name)
				end
			end
		end
		if not hasStack then
			SetTexts(columnTitle, { EntryCount = "" })
		end
		return PlaceBelow(control:GetNamedChild("Footer"), lastControl), hasRows
	end
end

function KelaPadUI.ProductMaterialInfoOnInitialize(control)
	control.SetRawProductPrices = function(productLink, prices, lastControl)
		local header = PlaceBelow(control:GetNamedChild("Header"), lastControl)
		SetPriceTableHeader(header)
		SetTexts(header, {
			Title = TradingHouse.HasQualities(GetItemLinkItemType(productLink)) and " " or GetString(KELA_PRODUCT),
			TitleValue = GetItemQualityColor(GetItemLinkDisplayQuality(productLink)):Colorize(zo_strformat(SI_TOOLTIP_ITEM_NAME, GetItemLinkName(productLink))),
		})
		lastControl = header
		for _, provider in ipairs(TABLE_PROVIDERS) do
			local info = prices[provider.id]
			if info.Avg ~= 0 then
				lastControl = AddPriceTableRow(control, "KPUI_ProductMaterialInfoRow", "row"..provider.id, lastControl, provider.name, info)
			else
				HideRow(control, "row"..provider.id)
			end
		end
		return PlaceBelow(control:GetNamedChild("Footer"), lastControl)
	end
end

local MAX_COMPONENTS = 7

function KelaPadUI.CraftingInfoOnInitialize(control)
	-- components: { itemLink, quantity, price } each, price from ATT (see GetCurrentATTCraftingInfo)
	control.SetItemPrices = function(components, lastControl)
		local header = PlaceBelow(control:GetNamedChild("Header"), lastControl)
		SetTexts(header, {
			Title = GetString(SI_PROVISIONER_INGREDIENTS_HEADER),
			Quantity = zo_iconFormatInheritColor("EsoUI/Art/MenuBar/Gamepad/gp_playerMenu_icon_inventory.dds", 15, 15)
				..zo_iconFormatInheritColor("esoui/art/icons/servicemappins/servicepin_bank.dds", 15, 15),
			ItemName = GetString(KELA_TRADING_ITEM),
			CurrencyTTC = GetString(KELA_TRADING_ITEM).."|cf23d8eTTC|r",
			CurrencyATT = GetString(KELA_TRADING_ITEM).."|cf58585ATT|r",
		})
		lastControl = header

		local totalATT, totalTTC = 0, 0
		local count = math.min(#components, MAX_COMPONENTS)
		for index = 1, count do
			local component = components[index]
			local quantity = component.quantity
			lastControl = PlaceRow(GetRow(control, "KPUI_CraftingInfoRow", "row"..index), lastControl)

			local bagCount, bankCount, craftBagCount = GetItemLinkStacks(component.itemLink)
			local owned = bagCount + bankCount + craftBagCount
			local isShort = quantity > owned
			lastControl:GetNamedChild("Quantity"):SetFont(isShort and "ZoFontGamepad22" or "ZoFontGamepad20")

			local infoTTC = TamrielTradeCentre and TamrielTradeCentrePrice and TamrielTradeCentrePrice:GetPriceInfo(component.itemLink)
			local priceTTC = infoTTC and infoTTC.Avg and infoTTC.Avg * quantity
			local priceATT = component.price and component.price * quantity
			totalTTC = totalTTC + (priceTTC or 0)
			totalATT = totalATT + (priceATT or 0)
			SetTexts(lastControl, {
				Quantity = (isShort and "|cDC8122" or "|cFFFFFF")..owned.."|r",
				ItemName = component.itemLink.." *"..quantity,
				CurrencyTTC = priceTTC and FormatNumber(priceTTC) or "N/A",
				CurrencyATT = priceATT and FormatNumber(priceATT) or "N/A",
			})
		end
		HideRowsAfter(control, count)

		local footer = PlaceBelow(control:GetNamedChild("Footer"), lastControl)
		SetTexts(footer, {
			SummaryLabel = GetString(KELA_TRADING_SUMMARY)..":",
			SummaryValueTTC = "|cf23d8e"..FormatNumber(totalTTC).."|r",
			SummaryValueATT = "|cf58585"..FormatNumber(totalATT).."|r",
		})
		return footer
	end
end
