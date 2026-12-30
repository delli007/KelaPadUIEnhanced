-- The Sets browser: every set in LibSets as a source for the shared GamepadBrowser, and the dialog a
-- set opens, where its items can be previewed, linked in chat and found on the map.

local KelaPadUI = KelaPadUI

local colors = KelaPadUI.Const.Colors

local SCENE_NAME = "Kela_Sets"
local SET_DIALOG = "KELA_SETS_LIST_DIALOG"

-- Override the core set-name format through the supported string API.
-- SI_ITEM_FORMAT_STR_SET_NAME is a numeric string ID and must not be reassigned.
SafeAddString(SI_ITEM_FORMAT_STR_SET_NAME, "<<1>> (<<2>>/<<3>>)", 6)

-- The browser, created the first time it is shown.
local browser

-- The base UI keeps this as a file-local constant.
local FORCE_FULL_DURABILITY = true

local KELA_SETS_DIALOG_ITEM_WEAPON = 1
local KELA_SETS_DIALOG_ITEM_LIGHTARMOR = 2
local KELA_SETS_DIALOG_ITEM_MEDIUMARMOR = 3
local KELA_SETS_DIALOG_ITEM_HEAVYARMOR = 4
local KELA_SETS_DIALOG_ITEM_JEWELRY = 5
local KELA_SETS_DIALOG_ITEM_UNIQUE = 6
-- The dialog's item dropdowns in the order they are listed.
local SETS_DIALOG_BASIC_TYPES = { KELA_SETS_DIALOG_ITEM_WEAPON, KELA_SETS_DIALOG_ITEM_LIGHTARMOR, KELA_SETS_DIALOG_ITEM_MEDIUMARMOR, KELA_SETS_DIALOG_ITEM_HEAVYARMOR, KELA_SETS_DIALOG_ITEM_JEWELRY, KELA_SETS_DIALOG_ITEM_UNIQUE }

-- Colors for the Set Type column. A LibSets set type that is not listed keeps the label's own color.
local SET_TYPE_COLORS = {
	[LIBSETS_SETTYPE_ARENA] = colors.COLOR_ORANGE,
	[LIBSETS_SETTYPE_BATTLEGROUND] = colors.COLOR_BLUE,
	[LIBSETS_SETTYPE_CRAFTED] = colors.COLOR_PINK,
	[LIBSETS_SETTYPE_CYRODIIL] = colors.COLOR_BLUE,
	[LIBSETS_SETTYPE_DAILYRANDOMDUNGEONANDICREWARD] = colors.COLOR_TEAL,
	[LIBSETS_SETTYPE_DUNGEON] = colors.COLOR_TEAL,
	[LIBSETS_SETTYPE_IMPERIALCITY] = colors.COLOR_BLUE,
	[LIBSETS_SETTYPE_MONSTER] = colors.COLOR_BROWN1,
	[LIBSETS_SETTYPE_OVERLAND] = colors.COLOR_GREEN,
	[LIBSETS_SETTYPE_SPECIAL] = colors.COLOR_MYTHIC,
	[LIBSETS_SETTYPE_TRIAL] = colors.COLOR_ORANGE,
	[LIBSETS_SETTYPE_MYTHIC] = colors.COLOR_MYTHIC,
}
local KelaSetObtainable = {
	ARMOR_LIGHT = 1,
	ARMOR_MEDIUM = 2,
	ARMOR_HEAVY = 3,
	ARMOR_COMPLECT = 4,
    WEAPON_INCOMPLECT = 5,
    WEAPON = 6,
	JEWELRY_INCOMPLECT = 7,
	JEWELRY = 8,
}
-- Light, medium, heavy: the order the Composition column lists them in.
local SET_ARMOR_TYPES = {
	{ armorType = ARMORTYPE_LIGHT, color = colors.COLOR_MAGICKA, short = KELA_SETSTYPE_ARMORTYPE_LIGHT, full = KELA_SETSTYPE_ARMORTYPE_LIGHTFULL, obtainable = KelaSetObtainable.ARMOR_LIGHT },
	{ armorType = ARMORTYPE_MEDIUM, color = colors.COLOR_STAMINA, short = KELA_SETSTYPE_ARMORTYPE_MEDIUM, full = KELA_SETSTYPE_ARMORTYPE_MEDIUMFULL, obtainable = KelaSetObtainable.ARMOR_MEDIUM },
	{ armorType = ARMORTYPE_HEAVY, color = colors.COLOR_HEALTH, short = KELA_SETSTYPE_ARMORTYPE_HEAVY, full = KELA_SETSTYPE_ARMORTYPE_HEAVYFULL, obtainable = KelaSetObtainable.ARMOR_HEAVY },
}
local SET_ARMOR_SLOTS = { EQUIP_TYPE_CHEST, EQUIP_TYPE_FEET, EQUIP_TYPE_HAND, EQUIP_TYPE_HEAD, EQUIP_TYPE_LEGS, EQUIP_TYPE_SHOULDERS, EQUIP_TYPE_WAIST }
local SET_WEAPON_SLOTS = { EQUIP_TYPE_ONE_HAND, EQUIP_TYPE_TWO_HAND }
local SET_JEWELRY_SLOTS = { EQUIP_TYPE_NECK, EQUIP_TYPE_RING }

-- The set dialog's item dropdowns list weapons and worn items in these orders.
local DIALOG_WEAPON_ORDER = {
	WEAPONTYPE_SHIELD,
	WEAPONTYPE_FIRE_STAFF,
	WEAPONTYPE_FROST_STAFF,
	WEAPONTYPE_LIGHTNING_STAFF,
	WEAPONTYPE_HEALING_STAFF,
	WEAPONTYPE_BOW,
	WEAPONTYPE_DAGGER,
	WEAPONTYPE_AXE,
	WEAPONTYPE_HAMMER,
	WEAPONTYPE_SWORD,
	WEAPONTYPE_TWO_HANDED_AXE,
	WEAPONTYPE_TWO_HANDED_HAMMER,
	WEAPONTYPE_TWO_HANDED_SWORD,
}
local DIALOG_ARMOR_ORDER = {
	{ equipType = EQUIP_TYPE_HEAD, equipSlot = EQUIP_SLOT_HEAD },
	{ equipType = EQUIP_TYPE_CHEST, equipSlot = EQUIP_SLOT_CHEST },
	{ equipType = EQUIP_TYPE_SHOULDERS, equipSlot = EQUIP_SLOT_SHOULDERS },
	{ equipType = EQUIP_TYPE_WAIST, equipSlot = EQUIP_SLOT_WAIST },
	{ equipType = EQUIP_TYPE_HAND, equipSlot = EQUIP_SLOT_HAND },
	{ equipType = EQUIP_TYPE_LEGS, equipSlot = EQUIP_SLOT_LEGS },
	{ equipType = EQUIP_TYPE_FEET, equipSlot = EQUIP_SLOT_FEET },
	{ equipType = EQUIP_TYPE_NECK, equipSlot = EQUIP_SLOT_NECK },
	{ equipType = EQUIP_TYPE_RING, equipSlot = EQUIP_SLOT_RING1 },
}
-- The dropdown each armor type goes in. Jewelry is armor of no type.
local DIALOG_ITEM_BY_ARMOR_TYPE = {
	[ARMORTYPE_NONE] = KELA_SETS_DIALOG_ITEM_JEWELRY,
	[ARMORTYPE_LIGHT] = KELA_SETS_DIALOG_ITEM_LIGHTARMOR,
	[ARMORTYPE_MEDIUM] = KELA_SETS_DIALOG_ITEM_MEDIUMARMOR,
	[ARMORTYPE_HEAVY] = KELA_SETS_DIALOG_ITEM_HEAVYARMOR,
}
-- Possible-bonus filter groups. 1-6 keep their original numbers; 7-10 were
-- added later. KELA_SETSBONUSGROUP<n> is each group's label.
local KelaSetBonusGroup = {
	MAGICKA = 1,
	HEALTH = 2,
	STAMINA = 3,
	SPELL = 4,
	WEAPON = 5,
	RESIST = 6,
	CRITICAL = 7,
	PENETRATION = 8,
	HEALING = 9,
	RECOVERY = 10,
}
local KELA_SET_BONUS_GROUP_COUNT = 10

-- SI_DERIVEDSTATS<n> stat names found in a set's bonus text, and the groups
-- each one counts toward. A stat can count toward several groups (Magicka
-- Recovery is both Magicka and Recovery). Mount stats are not mapped.
local BONUS_GROUPS_BY_STAT = {
	[1] = { KelaSetBonusGroup.WEAPON }, -- Attack Power
	[2] = { KelaSetBonusGroup.WEAPON, KelaSetBonusGroup.SPELL }, -- Weapon and Spell Damage
	[3] = { KelaSetBonusGroup.RESIST }, -- Armor
	[4] = { KelaSetBonusGroup.MAGICKA }, -- Maximum Magicka
	[5] = { KelaSetBonusGroup.MAGICKA, KelaSetBonusGroup.RECOVERY }, -- Magicka Recovery
	[6] = { KelaSetBonusGroup.MAGICKA, KelaSetBonusGroup.RECOVERY }, -- Magicka Recovery Idle
	[7] = { KelaSetBonusGroup.HEALTH }, -- Maximum Health
	[8] = { KelaSetBonusGroup.HEALTH, KelaSetBonusGroup.RECOVERY }, -- Health Recovery
	[9] = { KelaSetBonusGroup.HEALTH, KelaSetBonusGroup.RECOVERY }, -- Health Recovery Idle
	[10] = { KelaSetBonusGroup.HEALING }, -- Healing Taken
	[11] = { KelaSetBonusGroup.RESIST }, -- Dodge
	[12] = { KelaSetBonusGroup.HEALING }, -- Healing Done
	[13] = { KelaSetBonusGroup.RESIST }, -- Spell Resistance
	[14] = { KelaSetBonusGroup.RESIST }, -- Block
	[15] = { KelaSetBonusGroup.RESIST }, -- Bleed Resistance
	[16] = { KelaSetBonusGroup.WEAPON, KelaSetBonusGroup.CRITICAL }, -- Weapon Critical
	[20] = { KelaSetBonusGroup.RESIST }, -- Resistance
	[22] = { KelaSetBonusGroup.RESIST }, -- Physical Resistance
	[23] = { KelaSetBonusGroup.SPELL, KelaSetBonusGroup.CRITICAL }, -- Spell Critical
	[24] = { KelaSetBonusGroup.RESIST }, -- Critical Resistance
	[25] = { KelaSetBonusGroup.SPELL }, -- Spell Damage
	[26] = { KelaSetBonusGroup.RESIST }, -- Spell Resistance
	[27] = { KelaSetBonusGroup.PENETRATION }, -- Offensive Penetration
	[28] = { KelaSetBonusGroup.CRITICAL }, -- Critical Chance
	[29] = { KelaSetBonusGroup.STAMINA }, -- Maximum Stamina
	[30] = { KelaSetBonusGroup.STAMINA, KelaSetBonusGroup.RECOVERY }, -- Stamina Recovery
	[31] = { KelaSetBonusGroup.STAMINA, KelaSetBonusGroup.RECOVERY }, -- Stamina Recovery Idle
	[32] = { KelaSetBonusGroup.WEAPON }, -- Miss
	[33] = { KelaSetBonusGroup.WEAPON, KelaSetBonusGroup.PENETRATION }, -- Physical Penetration
	[34] = { KelaSetBonusGroup.SPELL, KelaSetBonusGroup.PENETRATION }, -- Spell Penetration
	[35] = { KelaSetBonusGroup.WEAPON }, -- Weapon Damage
	[37] = { KelaSetBonusGroup.RESIST }, -- Generic Resistance
	[38] = { KelaSetBonusGroup.RESIST }, -- Physical Resistance
	[39] = { KelaSetBonusGroup.RESIST }, -- Flame Resistance
	[40] = { KelaSetBonusGroup.RESIST }, -- Shock Resistance
	[41] = { KelaSetBonusGroup.RESIST }, -- Oblivion Resistance
	[42] = { KelaSetBonusGroup.RESIST }, -- Frost Resistance
	[43] = { KelaSetBonusGroup.RESIST }, -- Earth Resistance
	[44] = { KelaSetBonusGroup.RESIST }, -- Magic Resistance
	[45] = { KelaSetBonusGroup.RESIST }, -- Drowning Resistance
	[46] = { KelaSetBonusGroup.RESIST }, -- Disease Resistance
	[47] = { KelaSetBonusGroup.RESIST }, -- Poison Resistance
}

-- ---------------------------------------------------------------------------
-- The sets
-- ---------------------------------------------------------------------------

-- Every set, by name; filled once by LoadSets.
local sets = {}

-- Multi-part zones end in a roman numeral ("... I", "... II"); the part is not shown.
local function StripZonePart(zoneName)
	return zoneName:match("^(.-)%s+I+$") or zoneName
end

-- Reads LibSets' own table of what each set holds, so no item is built to find out.
local function HasSlot(setID, equipTypes)
	for _, equipType in ipairs(equipTypes) do
		if LibSets.IsEquipTypeSet(setID, equipType) then
			return true
		end
	end
	return false
end

local function GetBindType(setID, equipTypes)
	local itemId = LibSets.GetSetItemId(setID, nil, equipTypes)
	local bindType = itemId and GetItemLinkBindType(LibSets.buildItemLink(itemId, 370))
	return bindType == BIND_TYPE_ON_PICKUP_BACKPACK and BIND_TYPE_ON_PICKUP or bindType
end

-- The armor part of the Composition column: "Armor " with a letter (short) or name (full) per weight.
local function AddArmorComposition(set)
	local armorTypes = LibSets.GetSetArmorTypes(set.setID)
	local plain, short, full = "", "", {}
	for _, armor in ipairs(SET_ARMOR_TYPES) do
		if armorTypes[armor.armorType] then
			plain = plain..GetString(armor.short)
			short = short..armor.color:Colorize(GetString(armor.short))
			full[#full + 1] = armor.color:Colorize(GetString(armor.full))
			table.insert(set.setObtainableItemsTable, armor.obtainable)
		end
	end
	if #full == #SET_ARMOR_TYPES then
		table.insert(set.setObtainableItemsTable, KelaSetObtainable.ARMOR_COMPLECT)
	end
	local armorText = colors.COLOR_WHITE:Colorize(GetString(KELA_SETSTYPE_ARMOR)).." "
	set.setObtainableItemsSort = GetString(KELA_SETSTYPE_ARMOR).." "..plain
	set.setObtainableItems = armorText..short
	set.setObtainableItemsFull = armorText..table.concat(full, "/")
end

local function AddComposition(set, text, color, obtainable)
	local separator = set.setObtainableItemsSort ~= "" and ", " or ""
	local coloredText = separator..color:Colorize(text)
	set.setObtainableItemsSort = set.setObtainableItemsSort..separator..text
	set.setObtainableItems = set.setObtainableItems..coloredText
	set.setObtainableItemsFull = set.setObtainableItemsFull..coloredText
	table.insert(set.setObtainableItemsTable, obtainable)
end

-- What a set is made of: text to sort by, the short and full colored text and the KelaSetObtainable
-- values it counts as; and its bind type, from a jewelry piece, else a weapon, else armor.
local function AddItemInfo(set)
	local setID = set.setID
	local hasArmor = HasSlot(setID, SET_ARMOR_SLOTS)
	local hasWeapons = HasSlot(setID, SET_WEAPON_SLOTS)
	local hasJewelry = HasSlot(setID, SET_JEWELRY_SLOTS)
	set.setObtainableItemsSort, set.setObtainableItems, set.setObtainableItemsFull = "", "", ""
	set.setObtainableItemsTable = {}
	if hasArmor then
		AddArmorComposition(set)
	end
	if hasWeapons then
		AddComposition(set, GetString(KELA_SETSTYPE_WEAPON), colors.COLOR_GOLD,
			(hasArmor or hasJewelry) and KelaSetObtainable.WEAPON_INCOMPLECT or KelaSetObtainable.WEAPON)
	end
	if hasJewelry then
		AddComposition(set, GetString(KELA_SETSTYPE_JEWELRY), colors.COLOR_VIOLET,
			(hasArmor or hasWeapons) and KelaSetObtainable.JEWELRY_INCOMPLECT or KelaSetObtainable.JEWELRY)
	end
	set.setBindType = GetBindType(setID, hasJewelry and SET_JEWELRY_SLOTS or hasWeapons and SET_WEAPON_SLOTS or SET_ARMOR_SLOTS)
end

-- The bonus groups that have a stat, with its name in lower case.
local function GetBonusStats()
	local stats = {}
	for stat, groups in pairs(BONUS_GROUPS_BY_STAT) do
		local name = zo_strlower(GetString("SI_DERIVEDSTATS", stat))
		if name ~= "" then
			stats[#stats + 1] = { name = name, groups = groups }
		end
	end
	return stats
end

local function AddBonusGroups(set, bonusText, bonusStats)
	for _, stat in ipairs(bonusStats) do
		if zo_plainstrfind(bonusText, stat.name) then
			for _, group in ipairs(stat.groups) do
				table.insert(set.setBonusesTable, group)
			end
		end
	end
end

-- Adds the bonus groups a set counts toward, and returns the text of its bonuses for the search.
local function AddBonusInfo(set, bonusStats)
	set.setBonusesTable = {}
	local itemLink = LibSets.buildItemLink(LibSets.GetSetItemId(set.setID), 370)
	if not itemLink then
		return ""
	end
	local texts = {}
	local _, _, numBonuses = GetItemLinkSetInfo(itemLink, false)
	for index = 1, numBonuses do
		local _, bonusText = GetItemLinkSetBonusInfo(itemLink, false, index)
		texts[index] = zo_strlower(bonusText)
		AddBonusGroups(set, texts[index], bonusStats)
	end
	return table.concat(texts, "\n")
end

local function AddAllianceIcon(zoneName, zoneId)
	local icon = GetAllianceSymbolIcon(KelaPadUI.GetAlliance(zoneId))
	return icon and zoneName..zo_iconFormat(icon, 24, 24) or zoneName
end

-- The name of a drop zone, with the zone it is part of, and whether it is part of one.
local function GetZoneText(zoneId, parentZoneId)
	local zoneName, parentName = LibSets.GetZoneName(zoneId), LibSets.GetZoneName(parentZoneId)
	if zoneName == parentName then
		return AddAllianceIcon(zoneName, zoneId), false
	end
	return StripZonePart(zoneName).." ("..AddAllianceIcon(parentName, parentZoneId)..")", true
end

-- The Search Area column lists the first drop zone and the others that are zones of their own.
local function AddZoneInfo(set, zoneIds)
	set.setZoneIds = zoneIds
	set.setParentZonesTable = {}
	for index, zoneId in ipairs(zoneIds or {}) do
		local parentZoneId = GetParentZoneId(zoneId)
		table.insert(set.setParentZonesTable, parentZoneId)
		set.canTeleport = set.canTeleport or GetMapIndexByZoneId(zoneId) or GetMapIndexByZoneId(parentZoneId)
		if set.setSource ~= LIBSETS_SETTYPE_SPECIAL then
			local zoneText, isPartOfZone = GetZoneText(zoneId, parentZoneId)
			if index == 1 then
				set.setZoneNames = zoneText
			elseif not isPartOfZone and not zo_plainstrfind(set.setZoneNames, zoneText) then
				set.setZoneNames = set.setZoneNames..", "..zoneText
			end
		end
	end
end

-- The ways to get a set, each once: short names, and a numbered list for the tooltip. LibSets describes
-- only some of them, so the others are listed by name, and it leaves out the name of one it does not know.
local function AddDropMechanics(set, dropMechanics)
	local names, lines, seen = {}, {}, {}
	for _, dropMechanic in ipairs(dropMechanics or {}) do
		local name, description = LibSets.GetDropMechanicName(dropMechanic)
		if name and not seen[name] then
			seen[name] = true
			names[#names + 1] = name
			lines[#lines + 1] = colors.COLOR_BROWN:Colorize(#names..".  "..(description or name))
		end
	end
	if #names > 0 then
		set.DMText = table.concat(names, ", ")
		set.DMTextFull = table.concat(lines, "\n")
	end
end

-- A table lists the pieces, each true when only veteran mode drops it.
local function IsVeteranSet(veteran)
	if type(veteran) == "table" then
		return ZO_IsElementInNonContiguousTable(veteran, true)
	end
	return veteran
end

local function AddTypeName(set)
	set.setTypeNameSort = LibSets.GetSetTypeName(set.setSource) or ""
	if set.setSource == LIBSETS_SETTYPE_CRAFTED then
		set.setTypeNameSort = set.setTypeNameSort.." ("..tostring(set.setTraits)..")"
	end
	local typeColor = SET_TYPE_COLORS[set.setSource]
	set.setTypeName = typeColor and typeColor:Colorize(set.setTypeNameSort) or set.setTypeNameSort
end

local function HasWayshrine(wayshrines)
	for _, nodeIndex in ipairs(wayshrines) do
		if nodeIndex > 0 then
			return true
		end
	end
	return false
end

-- Text without color and icon markup, in lower case.
local function GetSearchText(...)
	local text = zo_strlower(table.concat({ ... }, "\n"))
	return (text:gsub("|c%x%x%x%x%x%x", ""):gsub("|r", ""):gsub("|t.-|t", ""))
end

local function CreateSet(setID, bonusStats)
	local info = LibSets.GetSetInfo(setID, true) -- without the item ids
	local set =
	{
		setID = setID,
		-- LibSets lists a name only for the languages it has one for: fall back to English, then the id.
		setName = LibSets.GetSetName(setID) or LibSets.GetSetName(setID, "en") or ("["..setID.."]"),
		setSource = info.setType,
		setDLCID = info.dlcId,
		setDLCName = LibSets.GetDLCName(info.dlcId),
		setTraits = info.traitsNeeded,
		setVeteran = IsVeteranSet(info.veteran),
		setWayshrines = info.wayshrines,
		setWayshrinesTrue = HasWayshrine(info.wayshrines),
	}
	if set.setVeteran then
		set.setName = set.setName.." ("..colors.COLOR_ORANGE:Colorize(GetString(KELA_SETS_VETERAN))..")"
	end
	AddTypeName(set)
	AddItemInfo(set)
	AddZoneInfo(set, info.zoneIds)
	AddDropMechanics(set, info.dropMechanic)
	set.zoneSort = set.setZoneNames or ""
	set.searchText = GetSearchText(set.setName, set.setDLCName, set.setTypeNameSort, set.setObtainableItemsSort,
		set.setObtainableItemsFull, set.zoneSort, set.DMText or "", set.DMTextFull or "", AddBonusInfo(set, bonusStats))
	return set
end

local function LoadSets()
	local bonusStats = GetBonusStats()
	for setID, isActive in pairs(LibSets.GetAllSetIds()) do
		if isActive then
			sets[#sets + 1] = CreateSet(setID, bonusStats)
		end
	end
	table.sort(sets, function(a, b)
		return zo_strlower(a.setName) < zo_strlower(b.setName)
	end)
end

-- ---------------------------------------------------------------------------
-- The dialog of one set
-- ---------------------------------------------------------------------------

local SetDialog = {}

local function SetupDialogRow(control, data, ...)
	ZO_SharedGamepadEntry_OnSetup(control, data, ...)
	control.label:SetFont("ZoFontGamepad34")
end

local function ClearDialogTooltips()
	KelaPadUI.GamepadTooltips:ClearTooltip(KelaPadUI.TooltipType.LEFT_DIALOG)
	KelaPadUI.GamepadTooltips:ClearTooltip(KelaPadUI.TooltipType.COMPARE)
	KelaPadUI.GamepadTooltips:ClearTooltip(KelaPadUI.TooltipType.COMPARE2)
end

-- Pans the world map to a set's location without touching the core pin
-- manager. Wayshrine rows pass a fast-travel node index; zone rows pass the
-- zone name, matched as plain text against the map's wayshrine names, with a
-- known wayshrine on the map as the fallback.
local function PanToSetPin(pinName, nodeIndex)
	local pinManager = ZO_WorldMap_GetPinManager()
	if not pinManager then return end
	local search = pinName and pinName ~= "" and zo_strlower(pinName)
	local match, fallback
	for _, pin in pairs(pinManager:GetActiveObjects()) do
		local pinNodeIndex = pin:GetFastTravelNodeIndex()
		if pinNodeIndex then
			if not search and pinNodeIndex == nodeIndex then
				match = pin
				break
			end
			local _, name, _, _, _, _, poiType = GetFastTravelNodeInfo(pinNodeIndex)
			if search and name and zo_plainstrfind(zo_strlower(name), search) then
				match = pin
				break
			elseif not fallback and poiType == POI_TYPE_WAYSHRINE and HasCompletedFastTravelNodePOI(pinNodeIndex) then
				fallback = pin
			end
		end
	end
	local pin = match or fallback
	if pin then
		ZO_WorldMap_PanToNormalizedPosition(pin:GetNormalizedPosition())
	end
end

local function ShowOnMap(target)
	SCENE_MANAGER:Push("gamepad_worldMap")
	zo_callLater(function()
		ZO_WorldMap_SetMapByIndex(target.mapIndex)
	end, 250)
	zo_callLater(function()
		PanToSetPin(target.pinName, target.nodeIndex)
	end, 350)
end

function SetDialog:Show(set)
	self.set = set
	self.mapTarget = nil
	browser:ShowDetails(nil)
	ZO_Dialogs_ShowPlatformDialog(SET_DIALOG)
end

-- Runs when the dialog is gone and the keybinds below it are back, however it was closed.
function SetDialog:OnFinished()
	if self.mapTarget then
		ShowOnMap(self.mapTarget)
	elseif browser:IsShowing() then
		browser:ShowDetails(self.set)
	end
end

function SetDialog:CreateMapPinRows(dialog)
	local data = self.set
	if not data.canTeleport then return end

	local rows = dialog.info.parametricList
	local firstRow = true

	local function SelectPlace(dialog)
		self.mapTarget = dialog.entryList:GetTargetData()
		dialog.info.blockDialogReleaseOnPress = false
	end

	-- A row that opens the map at a wayshrine (nodeIndex) or at a place by its name (pinName).
	local function AddRow(zoneID, text, mapIndex, nodeIndex, pinName)
		local icon = GetAllianceSymbolIcon(KelaPadUI.GetAlliance(zoneID))
		rows[#rows + 1] =
		{
			template = "ZO_GamepadFullWidthLeftLabelEntryTemplate",
			header = firstRow and GetString(KELA_SETS_DIALOG_ZONES) or nil,
			headerTemplate = "ZO_GamepadMenuEntryFullWidthHeaderTemplate",
			templateData =
			{
				mapIndex = mapIndex,
				nodeIndex = nodeIndex,
				pinName = pinName,
				text = icon and zo_iconFormat(icon, 44, 44).." "..text or text,
				setup = SetupDialogRow,
				callback = SelectPlace,
			},
		}
		firstRow = false
	end

	-- LibSets lists the same place several times: one row for each wayshrine or zone.
	local isListed = {}
	if data.setWayshrinesTrue then
		for _, nodeIndex in ipairs(data.setWayshrines) do
			local zoneID = LibSets.GetWayshrinesZoneId(nodeIndex)
			local mapIndex = zoneID and GetMapIndexByZoneId(zoneID)
			if mapIndex and not isListed[nodeIndex] then
				local wayshrineName = select(2, GetFastTravelNodeInfo(nodeIndex))
				AddRow(zoneID, LibSets.GetZoneName(zoneID)..": "..wayshrineName, mapIndex, nodeIndex)
				isListed[nodeIndex] = true
			end
		end
	elseif data.setZoneIds then
		for _, placeID in ipairs(data.setZoneIds) do
			local placeName = LibSets.GetZoneName(placeID)
			local parentZoneID = GetParentZoneId(placeID)
			local parentName = LibSets.GetZoneName(parentZoneID)
			local isPartOfZone = placeName ~= parentName
			local zoneID = isPartOfZone and parentZoneID or placeID
			local mapIndex = GetMapIndexByZoneId(zoneID)
			if mapIndex and not isListed[zoneID] then
				AddRow(zoneID, isPartOfZone and parentName..": "..StripZonePart(placeName) or placeName, mapIndex, nil, placeName)
				isListed[zoneID] = true
			end
		end
	end
end

function SetDialog:BuildSetsObtainableItemsData(dialog)
	local setID = self.set.setID
	for _, basicType in ipairs(SETS_DIALOG_BASIC_TYPES) do
		self.setsObtainableData[basicType]:Clear()
	end

	local setItemIds = LibSets.GetSetItemIds(setID)
	if not setItemIds then return end
	-- The lowest item id of each kind is the one shown, so the choice does not depend on pairs() order.
	local sortedItemIds = {}
	for setItemId, isCorrect in pairs(setItemIds) do
		if isCorrect == 1 then
			sortedItemIds[#sortedItemIds + 1] = setItemId
		end
	end
	table.sort(sortedItemIds)

	-- Item ids by dropdown: weapons by weapon type, the rest by equip type. Named items (the ones with
	-- flavor text) have their own dropdown, which holds both.
	local weapons, worn = {}, {}
	for _, basicType in ipairs(SETS_DIALOG_BASIC_TYPES) do
		weapons[basicType] = {}
		worn[basicType] = {}
	end
	for _, setItemId in ipairs(sortedItemIds) do
		local itemLink = LibSets.buildItemLink(setItemId)
		local itemType = GetItemLinkItemType(itemLink)
		local isNamed = GetItemLinkFlavorText(itemLink) ~= ""
		local items, kind
		if itemType == ITEMTYPE_WEAPON then
			items = weapons[isNamed and KELA_SETS_DIALOG_ITEM_UNIQUE or KELA_SETS_DIALOG_ITEM_WEAPON]
			kind = GetItemLinkWeaponType(itemLink)
		elseif isNamed or itemType == ITEMTYPE_ARMOR then
			items = worn[isNamed and KELA_SETS_DIALOG_ITEM_UNIQUE or DIALOG_ITEM_BY_ARMOR_TYPE[GetItemLinkArmorType(itemLink)]]
			kind = GetItemLinkEquipType(itemLink)
		end
		if items and not items[kind] then
			items[kind] = setItemId
		end
	end

	local hasItems = {}
	local function AddItem(basicType, setItemId, kind, equipSlot)
		if setItemId then
			local entry = ZO_ComboBox_Base:CreateItemEntry(GetItemLinkName(LibSets.buildItemLink(setItemId)))
			entry.equipSlot = equipSlot
			entry.setItemId = setItemId
			entry.equipType = kind
			self.setsObtainableData[basicType]:AddItem(entry)
			hasItems[basicType] = true
		end
	end
	for _, basicType in ipairs(SETS_DIALOG_BASIC_TYPES) do
		for _, weaponType in ipairs(DIALOG_WEAPON_ORDER) do
			AddItem(basicType, weapons[basicType][weaponType], weaponType,
				weaponType == WEAPONTYPE_SHIELD and EQUIP_SLOT_OFF_HAND or EQUIP_SLOT_MAIN_HAND)
		end
		for _, armor in ipairs(DIALOG_ARMOR_ORDER) do
			AddItem(basicType, worn[basicType][armor.equipType], armor.equipType, armor.equipSlot)
		end
		if hasItems[basicType] then
			table.insert(dialog.info.parametricList,
				self:CreateMultiSelectionSetsDropdown(basicType, GetString(KELA_SETS_ITEM_DROPDOWN_TEXT), self.setsObtainableData[basicType]))
		end
	end

	local listItem = 
    {
        template = "ZO_GamepadFullWidthLeftLabelEntryTemplate",
        -- A dialog keeps the header template of the first row that uses a row template: this one.
        headerTemplate = "ZO_GamepadMenuEntryFullWidthHeaderTemplate",
        templateData = 
		{
			text = GetString(KELA_SETS_DIALOG_SEND).." "..zo_iconFormat("EsoUI/Art/MenuBar/Gamepad/gp_playerMenu_icon_textChat.dds", 44, 44),
			setup = SetupDialogRow,
			visible = not self.setIsBoundOnUp, 
			callback = function(dialog)
				if self.itemTableDirty then
					dialog.info.blockDialogReleaseOnPress = false
					CHAT_SYSTEM:StartTextEntry(GetString(KELA_SETS_DIALOG_WTB))
					-- Dropdown order, then equip type order: the links go in the same way every time.
					for _, basicType in ipairs(SETS_DIALOG_BASIC_TYPES) do
						local equipTypes = self.itemsIDToChat[basicType]
						if type(equipTypes) == "table" then
							local equipTypeKeys = {}
							for equipType in pairs(equipTypes) do
								equipTypeKeys[#equipTypeKeys + 1] = equipType
							end
							table.sort(equipTypeKeys)
							for _, equipType in ipairs(equipTypeKeys) do
								ZO_LinkHandler_InsertLink(LibSets.buildItemLink(equipTypes[equipType], self.currentQualityDropdownIndex + 366))
							end
						end
					end
					local chatSystem = SYSTEMS:GetObject("ChatSystem")
					chatSystem:Maximize()
				end
            end,
		},
    }
	table.insert(dialog.info.parametricList, listItem)
end

function SetDialog:CreateMultiSelectionSetsDropdown(basicType, multiSelectionText, dropdownData)

	local function refreshDialogSetInfoTooltip (itemData)
		ClearDialogTooltips()
		local itemLink = LibSets.buildItemLink(itemData.setItemId, self.currentQualityDropdownIndex + 366)
		local equipSlot = itemData.equipSlot
		KelaPadUI.GamepadTooltips:LayoutItem(KelaPadUI.TooltipType.LEFT_DIALOG, itemLink, NOT_EQUIPPED, NO_CREATOR_NAME, FORCE_FULL_DURABILITY)
		if self.compareView then 
			KelaPadUI.GamepadTooltips:LayoutItemStatComparisonItemLink(KelaPadUI.TooltipType.COMPARE, itemLink, equipSlot)
			local itemLinkCompared =  GetItemLink(BAG_WORN, equipSlot)
			if itemLinkCompared and itemLinkCompared ~= "" then 
				KelaPadUI.GamepadTooltips:LayoutBagItem(KelaPadUI.TooltipType.COMPARE2, BAG_WORN, equipSlot)
			else
				KelaPadUI.GamepadTooltips:LayoutDescriptionTooltip(KelaPadUI.TooltipType.COMPARE2, GetString("SI_EQUIPSLOT", equipSlot), GetString(KELA_SETS_DIALOG_COMPARE_WRONGEQUIPSLOT))
			end
		end
	end

    return
    {
        template = "ZO_GamepadMultiSelectionDropdownItem",
        templateData = 
        {
            setup = function(control, data, selected, reselectingDuringRebuild, enabled, active)
                local dropdown = control.dropdown
				dropdown.basicType = basicType
				dropdown.dropdownData = dropdownData
                self.dialogDropdowns[basicType] = dropdown
				dropdown.isKelaDialogSetItemsDropdown = true
				dropdown.m_font = "ZoFontGamepad22"
				dropdown.m_highlightFont = "ZoFontGamepad27"
				dropdown.m_fontRatio = 2
                dropdown:SetNormalColor(ZO_GAMEPAD_COMPONENT_COLORS.UNSELECTED_INACTIVE:UnpackRGB())
                dropdown:SetHighlightedColor(ZO_GAMEPAD_COMPONENT_COLORS.SELECTED_ACTIVE:UnpackRGB())
                dropdown:SetSelectedItemTextColor(selected)
                dropdown:SetSortsItems(false)
                dropdown:SetNoSelectionText(GetString("KELA_SETS_METADATAATTRIBUTE", dropdown.basicType))
                dropdown:SetMultiSelectionTextFormatter(multiSelectionText)				
				dropdown.refreshTooltipFunction = refreshDialogSetInfoTooltip	
				-- The row control is reused, so take off the callbacks the last setup put on it before adding
				-- these, or every setup would add another copy.
				local previous = dropdown.kelaCallbacks
				if previous then
					dropdown:UnregisterCallback("OnItemSelected", previous.selected)
					dropdown:UnregisterCallback("OnItemDeselected", previous.deselected)
					dropdown:UnregisterCallback("OnHideDropdown", previous.hidden)
				end
				local callbacks = {}
				dropdown.kelaCallbacks = callbacks
				callbacks.selected = function(itemControl, itemData)
					self.dialogSetItemsDoOne = false
					if not self.DialogSetItemsTooltipOn then
						if itemData.setItemId ~= "" then
							dropdown.itemData = itemData
							dropdown.refreshTooltipFunction(dropdown.itemData)
						end
						self.DialogSetItemsTooltipOn = true
					end
				end
				callbacks.deselected = function(itemControl, itemData)
					if self.DialogSetItemsTooltipOn then
						self.DialogSetItemsTooltipOn = false
					end
				end
				callbacks.hidden = function()
					if not self.dialogSetItemsDoOne then
						local dropdownData = dropdown.dropdownData
						self.itemsIDToChat[dropdown.basicType] = nil
						for i, k in pairs(dropdownData.selectedItems) do
							if (k["equipType"] and k["setItemId"]) then
								self.itemsIDToChat[dropdown.basicType] = self.itemsIDToChat[dropdown.basicType] or {}
								self.itemsIDToChat[dropdown.basicType][k["equipType"]] = k["setItemId"]
							end
						end
						self.itemTableDirty = next(self.itemsIDToChat) ~= nil
						self.dialogSetItemsDoOne = true
					end
					KelaPadUI.RefreshGamepadDialogKeybinds(SET_DIALOG)
					ClearDialogTooltips()
				end
				dropdown:RegisterCallback("OnItemSelected", callbacks.selected)
				dropdown:RegisterCallback("OnItemDeselected", callbacks.deselected)
				dropdown:RegisterCallback("OnHideDropdown", callbacks.hidden)
					dropdown:LoadData(dropdownData)
            end,
            callback = function(dialog)
                local targetData = dialog.entryList:GetTargetData()
                local targetControl = dialog.entryList:GetTargetControl()
                targetControl.dropdown:Activate()
            end,
        },
    }
end

function SetDialog:Register()
	self.dialogDropdowns = {}
	self.setIsBoundOnUp = false
	self.compareView = true	
	self.currentQualityDropdownIndex = 3
	
	-- drop-down lists
	self.itemsIDToChat = {}

	-- available items
	self.setsObtainableData = {}
	for _, basicType in ipairs(SETS_DIALOG_BASIC_TYPES) do
		self.setsObtainableData[basicType] = ZO_MultiSelection_ComboBox_Data_Gamepad:New()
	end

	self.setItemQuallityEntry = 		
	{
		template = "ZO_Gamepad_Dropdown_Item_FullWidth",
		header = GetString(KELA_SETS_DIALOG_REQUEST_HEADER),
		headerTemplate = "ZO_GamepadMenuEntryFullWidthHeaderTemplate",
		templateData =
		{
			setup = function(control, data, selected, reselectingDuringRebuild, enabled, active)
				ZO_SharedGamepadEntry_OnSetup(control, data, selected, reselectingDuringRebuild, enabled, active)
				local dropdown = control.dropdown
				self.qualityDropdown = dropdown
				
				dropdown.m_font = "ZoFontGamepad27"
				dropdown.m_highlightFont = "ZoFontGamepad34"
				dropdown:SetSortsItems(false)
				dropdown:ClearItems()
				local function CreateColorizedLabel(index)
					local color = GetItemQualityColor(index)
					local label = GetString("SI_ITEMQUALITY", index)
					return color:Colorize(label)
				end
				local function UpdateDropdownSelection(dropdown)
					local currentIndex 
					currentIndex = self.currentQualityDropdownIndex
					if currentIndex then
						dropdown:SetSelectedItemText(CreateColorizedLabel(currentIndex + 1))
					else
						dropdown:SetSelectedItemText(CreateColorizedLabel(3))
					end	
				end
				local function SelectSetsQuality(comboBox, name, entry, selectionChange)
					if selectionChange then
						self.currentQualityDropdownIndex = dropdown:GetHighlightedIndex()
					end
				end
				for quality = 2, 5 do
					dropdown:AddItem(ZO_ComboBox:CreateItemEntry(CreateColorizedLabel(quality), SelectSetsQuality, ZO_COMBOBOX_SUPRESS_UPDATE))
				end
				dropdown:UpdateItems()
				UpdateDropdownSelection(dropdown)
			end,
			callback = function(dialog)
				local targetControl = dialog.entryList:GetTargetControl()
				targetControl.dropdown:Activate()
				targetControl.dropdown:SetHighlightedItem(self.currentQualityDropdownIndex)
			end,
			isDropdown = true,	
		},
	}

    local setupFunction = function(dialog)
		self.itemsIDToChat = {}
		self.DialogSetItemsTooltipOn = false
		self.dialogSetItemsDoOne = false
		self.itemTableDirty = false	
		dialog.info.blockDialogReleaseOnPress = true
		dialog.info.parametricList = {}
		table.insert(dialog.info.parametricList, self.setItemQuallityEntry) 
		self:BuildSetsObtainableItemsData(dialog)
		
		self:CreateMapPinRows(dialog)
        dialog:setupFunc()
    end
	
	-- close lists when leaving the dialog unexpectedly
    local noChoiceCallback = function(dialog)
		for i, dropdown in pairs(self.dialogDropdowns) do
			dropdown:Deactivate(true)
		end
		if self.qualityDropdown then
			self.qualityDropdown:Deactivate(true)
		end
	end	

    -- Reset Filters
    local resetFilterButton =
    {
        keybind = "DIALOG_RESET",
        text = KELA_SETS_DIALOG_RESET_FILTERS,
        enabled = function(dialog)
            return self.itemTableDirty
        end,
        callback = function(dialog)
			dialog.info.setup(dialog)
        end,
    }

    KelaPadUI.RegisterGamepadDialog(SET_DIALOG,
    {
        gamepadInfo =
        {
            dialogType = GAMEPAD_DIALOGS.PARAMETRIC,
        },
		title =
		{
			text = function(dialog)
						return colors.COLOR_WHITE:Colorize(self.set.setName)
					end,
		},
		mainText = 
		{
			text = 	function(dialog)
						local data = self.set
						local color
						if data.setBindType == 1 then
							color = colors.COLOR_NOTSOON
							self.setIsBoundOnUp = true
						else
							color = colors.COLOR_SOON
							self.setIsBoundOnUp = false
						end
						local text = GetString(KELA_SETS_DIALOG_TEXT).."\n"..GetString(KELA_SETS_BOUNDDROPDOWN_HEADER)..": "..color:Colorize(GetString("KELA_SETSBOUND", data.setBindType))
						return text
					end,
		},	
        setup = setupFunction,
        parametricList = { },
        blockDialogReleaseOnPress = true,
        buttons =
        {
			{
				keybind = "DIALOG_PRIMARY",
				text = SI_GAMEPAD_SELECT_OPTION,
				callback = function(dialog)
					local targetData = dialog.entryList:GetTargetData()
					if targetData and targetData.callback then
						targetData.callback(dialog)
					end
				end,
			},
            {
                keybind = "DIALOG_NEGATIVE",
                text = SI_DIALOG_CANCEL,
                callback =  function(dialog)
					dialog.info.blockDialogReleaseOnPress = false
                end,
            },
            resetFilterButton,
        },
        noChoiceCallback = noChoiceCallback,
        finishedCallback = function() self:OnFinished() end,
    })
end


-- The two compare tooltips stand in a row to the right of the dialog's own.
local function AnchorTooltipRightOf(tooltipType, neighborType)
	local tooltips = KelaPadUI.GamepadTooltips.tooltips
	local control, neighbor = tooltips[tooltipType].control, tooltips[neighborType].control
	control:ClearAnchors()
	control:SetAnchor(TOPLEFT, neighbor, TOPRIGHT, 0, 0)
	control:SetAnchor(BOTTOMLEFT, neighbor, BOTTOMRIGHT, 0, 0)
end

-- ---------------------------------------------------------------------------
-- Filters
-- ---------------------------------------------------------------------------

local function AddOption(options, label, value)
	options[#options + 1] = { label = label, value = value }
end

-- Options named by the strings <prefix>1 to <prefix><last>.
local function AddStringOptions(options, prefix, last)
	for value = 1, last do
		AddOption(options, GetString(prefix, value), value)
	end
end

-- Every id in one of LibSets' id tables, by id, with LibSets' own name for it.
local function AddLibSetsOptions(options, ids, GetName)
	local sortedIds = {}
	for id in pairs(ids) do
		sortedIds[#sortedIds + 1] = id
	end
	table.sort(sortedIds)
	for _, id in ipairs(sortedIds) do
		AddOption(options, tostring(GetName(id)), id)
	end
end

-- The filters in the order they are listed. The source holds each one's value under `field`; `key` is
-- the set's own field, a value or a list of them.
local FILTERS =
{
	{ field = "setType", key = "setSource", caption = KELA_SETS_SOURCEDROPDOWN_HEADER, all = KELA_SETSSOURCE0,
		AddOptions = function(options) AddLibSetsOptions(options, LibSets.GetAllSetTypes(), LibSets.GetSetTypeName) end },
	{ field = "obtainable", key = "setObtainableItemsTable", caption = KELA_SETS_OBTAINABLEDROPDOWN_HEADER, all = KELA_SETSOBTAINABLE0,
		AddOptions = function(options) AddStringOptions(options, "KELA_SETSOBTAINABLE", KelaSetObtainable.JEWELRY) end },
	{ field = "bonusGroup", key = "setBonusesTable", caption = KELA_SETS_BONUSDROPDOWN_HEADER, all = KELA_SETSBONUSGROUP0,
		AddOptions = function(options) AddStringOptions(options, "KELA_SETSBONUSGROUP", KELA_SET_BONUS_GROUP_COUNT) end },
	{ field = "bindType", key = "setBindType", caption = KELA_SETS_BOUNDDROPDOWN_HEADER, all = KELA_SETSBOUND0,
		AddOptions = function(options) AddStringOptions(options, "KELA_SETSBOUND", BIND_TYPE_ON_EQUIP) end },
	{ field = "zoneId", key = "setParentZonesTable", caption = KELA_SETS_ZONEDROPDOWN_HEADER, all = KELA_SETSZONE0,
		AddOptions = function(options)
			for _, zoneData in ZONE_STORIES_MANAGER:ZoneListIterator() do
				AddOption(options, zoneData.name, zoneData.id)
			end
		end },
	{ field = "dlcId", key = "setDLCID", caption = KELA_SETS_DLCDROPDOWN_HEADER, all = KELA_SETSDLC0,
		AddOptions = function(options) AddLibSetsOptions(options, LibSets.GetAllDLCIds(), LibSets.GetDLCName) end },
}

-- A filter's options never change during a session, so they are built once.
local function GetFilterOptions(filter)
	if not filter.options then
		filter.options = { { label = GetString(filter.all) } }
		filter.AddOptions(filter.options)
	end
	return filter.options
end

-- ---------------------------------------------------------------------------
-- The browser's source
-- ---------------------------------------------------------------------------

local Browser = KelaPadUI.GamepadBrowser

local source =
{
	name = GetString(KELA_MAINMENU_SETS),
	rowFont = "ZoFontGamepadCondensed25",
	search = "",
	-- The set the others are compared with, or nil.
	comparedSet = nil,
}

function source:GetColumns()
	return
	{
		{ title = KELA_SETSLIST_HEADER_NAME, key = "setName", width = 270 },
		{ title = KELA_SETSLIST_HEADER_OBTAINABLEITEMS, key = "setObtainableItemsSort", width = 280 },
		{ title = KELA_SETSLIST_HEADER_SETTYPE, key = "setTypeNameSort", width = 130 },
		{ title = KELA_SETSLIST_HEADER_DROPZONE, key = "zoneSort", width = 330 },
		{ title = KELA_SETSLIST_HEADER_DLC, key = "setDLCName", width = 180 },
	}
end

function source:GetSortState()
	return "setName", ZO_SORT_ORDER_UP
end

function source:GetFilters()
	local filters = { Browser.SearchFilter(self, "search") }
	for _, filter in ipairs(FILTERS) do
		filters[#filters + 1] = Browser.ChoiceFilter(self, filter.field, filter.caption, function()
			return GetFilterOptions(filter)
		end)
	end
	return filters
end

function source:IsListed(set, needle)
	for _, filter in ipairs(FILTERS) do
		local wanted, value = self[filter.field], set[filter.key]
		if wanted ~= nil and value ~= wanted
			and not (type(value) == "table" and ZO_IsElementInNumericallyIndexedTable(value, wanted)) then
			return false
		end
	end
	return needle == "" or zo_plainstrfind(set.searchText, needle)
end

function source:GetRows()
	local rows = {}
	local needle = zo_strlower(self.search)
	for _, set in ipairs(sets) do
		if self:IsListed(set, needle) then
			rows[#rows + 1] = set
		end
	end
	return rows
end

function source:GetCellTexts(set)
	return { set.setName, set.setObtainableItems, set.setTypeName, set.zoneSort, set.setDLCName }
end

function source:GetTooltip(set)
	return "set", set, self.comparedSet ~= set and self.comparedSet or nil
end

function source:SetComparedSet(set)
	self.comparedSet = set
	Browser.Changed(self)
end

function source:GetActions(set)
	local actions =
	{
		{ label = GetString(SI_GAMEPAD_SELECT_OPTION), action = function() SetDialog:Show(set) end },
		{ label = GetString(KELA_SETSKEY_COMPARE), keybind = "UI_SHORTCUT_SECONDARY", action = function() self:SetComparedSet(set) end },
	}
	if self.comparedSet then
		actions[#actions + 1] = { label = GetString(KELA_SETSKEY_CLEARCOMPARE), keybind = "UI_SHORTCUT_QUATERNARY", action = function() self:SetComparedSet(nil) end }
	end
	if self.search ~= "" then
		actions[#actions + 1] = { label = GetString(KELA_SETSKEY_CLEARSEARCH), keybind = "UI_SHORTCUT_TERTIARY", action = function()
			self.search = ""
			Browser.Changed(self)
		end }
	end
	return actions
end

function KelaPadUI.ShowSets()
	if not browser then
		browser = Browser:New(SCENE_NAME)
		browser:SetSources({ source })
	end
	SCENE_MANAGER:Push(SCENE_NAME)
end

function KelaPadUI.SetupSets()
	LoadSets()
	SetDialog:Register()
	AnchorTooltipRightOf(KelaPadUI.TooltipType.COMPARE, KelaPadUI.TooltipType.LEFT_DIALOG)
	AnchorTooltipRightOf(KelaPadUI.TooltipType.COMPARE2, KelaPadUI.TooltipType.COMPARE)
end
