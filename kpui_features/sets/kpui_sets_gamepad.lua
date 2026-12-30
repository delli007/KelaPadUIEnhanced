local KelaPadUI = KelaPadUI

local colors = KelaPadUI.Const.Colors

local KELA_LAST_SELECTED_DATA = {}
local KELA_SETS_FIRST_SHOW = true

-- Override the core set-name format through the supported string API.
-- SI_ITEM_FORMAT_STR_SET_NAME is a numeric string ID and must not be reassigned.
SafeAddString(SI_ITEM_FORMAT_STR_SET_NAME, "<<1>> (<<2>>/<<3>>)", 6)

-- The sets screen and its scene, set by KelaPadUI.SetsOnInitialize and Kela_Sets:Initialize.
local KELA_SETS, KELA_SETS_SCENE

-- KELA_SETS
local Kela_Sets = ZO_Gamepad_ParametricList_Screen:Subclass()
-- The filter menu's rows are told apart by data.row, not by list position: the dropdowns are their
-- index in SETS_DROPDOWNS, and the free-text search row above them is this.
local KELA_SETS_ROW_SEARCH = 0

-- The base UI keeps these as file-local constants, so they are not globals.
-- Same values as the base game (scroll list and tooltip layout).
local ANIMATE_INSTANTLY = true
local FORCE_FULL_DURABILITY = true

local KELA_SETS_DIALOG_ITEM_WEAPON = 1
local KELA_SETS_DIALOG_ITEM_LIGHTARMOR = 2
local KELA_SETS_DIALOG_ITEM_MEDIUMARMOR = 3
local KELA_SETS_DIALOG_ITEM_HEAVYARMOR = 4
local KELA_SETS_DIALOG_ITEM_JEWELRY = 5
local KELA_SETS_DIALOG_ITEM_UNIQUE = 6
-- The dialog's item dropdowns in the order they are listed.
local SETS_DIALOG_BASIC_TYPES = { KELA_SETS_DIALOG_ITEM_WEAPON, KELA_SETS_DIALOG_ITEM_LIGHTARMOR, KELA_SETS_DIALOG_ITEM_MEDIUMARMOR, KELA_SETS_DIALOG_ITEM_HEAVYARMOR, KELA_SETS_DIALOG_ITEM_JEWELRY, KELA_SETS_DIALOG_ITEM_UNIQUE }

--KelaPadUI.SetsList
-- Column widths live in kpui_sets_list_gamepad.xml (XML reads only plain
-- globals): name 270, composition 280, set type 130, search area 330, DLC 180;
-- maximum total 1150. Name has room to spare; Composition and Search Area need the most.
local KELA_LIST_DATA = 1
local KELA_LIST_TEMPLATE = "Kela_Sets_List_Row_Gamepad"
local KELA_LIST_ENTRY_SORT_KEYS =
{
    ["setName"] 				= { },
    ["setObtainableItemsSort"] 	= { tiebreaker = "setName", tieBreakerSortOrder = ZO_SORT_ORDER_UP, caseInsensitive = true },
    ["setTypeNameSort"] 		= { tiebreaker = "setName", tieBreakerSortOrder = ZO_SORT_ORDER_UP, caseInsensitive = true },
    ["setZoneNames"]			= { tiebreaker = "setName", tieBreakerSortOrder = ZO_SORT_ORDER_UP },
    ["setDLCName"]  			= { tiebreaker = "setName", tieBreakerSortOrder = ZO_SORT_ORDER_UP },
	["keysByIndex"] 			= {
									[1] = "setName",
									[2] = "setObtainableItemsSort",
									[3] = "setTypeNameSort",
									[4] = "setZoneNames",
									[5] = "setDLCName",
									},
}

local noChoiceOrToMap = false
local KelaSetsMasterListInitialized = false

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

-- Choices named by the strings <prefix>1 to <prefix><last>.
local function StringChoices(prefix, last)
	return function(add)
		for value = 1, last do
			add(GetString(prefix, value), value)
		end
	end
end
-- Choices from LibSets: every id in one of its id tables, by id, with LibSets' own name for it.
local function LibSetsChoices(getIds, getName)
	return function(add)
		local ids = {}
		for id in pairs(getIds()) do
			ids[#ids + 1] = id
		end
		table.sort(ids)
		for _, id in ipairs(ids) do
			add(getName(id), id)
		end
	end
end
local function FieldIs(field)
	return function(data, value) return data[field] == value end
end
local function FieldHas(field)
	return function(data, value) return ZO_IsElementInNumericallyIndexedTable(data[field], value) end
end

-- The filter dropdowns, in the order they are listed. Each has its own row template, so a row never
-- gets another's dropdown. The first choice is always `all`, which does not filter.
local SETS_DROPDOWNS = {
	{ template = "KelaSourceDropdownTemplate", header = KELA_SETS_SOURCEDROPDOWN_HEADER, all = KELA_SETSSOURCE0,
		addChoices = LibSetsChoices(LibSets.GetAllSetTypes, LibSets.GetSetTypeName), matches = FieldIs("setSource") },
	{ template = "KelaObtainableDropdownTemplate", header = KELA_SETS_OBTAINABLEDROPDOWN_HEADER, all = KELA_SETSOBTAINABLE0,
		addChoices = StringChoices("KELA_SETSOBTAINABLE", 8), matches = FieldHas("setObtainableItemsTable") },
	{ template = "KelaBonusDropdownTemplate", header = KELA_SETS_BONUSDROPDOWN_HEADER, all = KELA_SETSBONUSGROUP0,
		addChoices = StringChoices("KELA_SETSBONUSGROUP", KELA_SET_BONUS_GROUP_COUNT), matches = FieldHas("setBonusesTable") },
	{ template = "KelaBoundDropdownTemplate", header = KELA_SETS_BOUNDDROPDOWN_HEADER, all = KELA_SETSBOUND0,
		addChoices = StringChoices("KELA_SETSBOUND", 2), matches = FieldIs("setBindType") },
	{ template = "KelaZoneDropdownTemplate", header = KELA_SETS_ZONEDROPDOWN_HEADER, all = KELA_SETSZONE0,
		addChoices = function(add)
			for _, zoneData in ZONE_STORIES_MANAGER:ZoneListIterator() do
				add(zoneData.name, zoneData.id)
			end
		end, matches = FieldHas("setParentZonesTable") },
	{ template = "KelaDLCDropdownTemplate", header = KELA_SETS_DLCDROPDOWN_HEADER, all = KELA_SETSDLC0,
		addChoices = LibSetsChoices(LibSets.GetAllDLCIds, LibSets.GetDLCName), matches = FieldIs("setDLCID") },
}

-- SI_DERIVEDSTATS<n> stat names found in a set's bonus text, and the groups
-- each one counts toward. A stat can count toward several groups (Magicka
-- Recovery is both Magicka and Recovery). Mount stats are not mapped.
local DerivedStatsForBonusGroup = {
	["SI_DERIVEDSTATS1"]  = { KelaSetBonusGroup.WEAPON },                                -- Attack Power
	["SI_DERIVEDSTATS2"]  = { KelaSetBonusGroup.WEAPON, KelaSetBonusGroup.SPELL },     -- Weapon and Spell Damage
	["SI_DERIVEDSTATS3"]  = { KelaSetBonusGroup.RESIST },                                -- Armor
	["SI_DERIVEDSTATS4"]  = { KelaSetBonusGroup.MAGICKA },                               -- Maximum Magicka
	["SI_DERIVEDSTATS5"]  = { KelaSetBonusGroup.MAGICKA, KelaSetBonusGroup.RECOVERY },  -- Magicka Recovery
	["SI_DERIVEDSTATS6"]  = { KelaSetBonusGroup.MAGICKA, KelaSetBonusGroup.RECOVERY },  -- Magicka Recovery Idle
	["SI_DERIVEDSTATS7"]  = { KelaSetBonusGroup.HEALTH },                                -- Maximum Health
	["SI_DERIVEDSTATS8"]  = { KelaSetBonusGroup.HEALTH, KelaSetBonusGroup.RECOVERY },   -- Health Recovery
	["SI_DERIVEDSTATS9"]  = { KelaSetBonusGroup.HEALTH, KelaSetBonusGroup.RECOVERY },   -- Health Recovery Idle
	["SI_DERIVEDSTATS10"] = { KelaSetBonusGroup.HEALING },                               -- Healing Taken
	["SI_DERIVEDSTATS11"] = { KelaSetBonusGroup.RESIST },                                -- Dodge
	["SI_DERIVEDSTATS12"] = { KelaSetBonusGroup.HEALING },                               -- Healing Done
	["SI_DERIVEDSTATS13"] = { KelaSetBonusGroup.RESIST },                                -- Spell Resistance
	["SI_DERIVEDSTATS14"] = { KelaSetBonusGroup.RESIST },                                -- Block
	["SI_DERIVEDSTATS15"] = { KelaSetBonusGroup.RESIST },                                -- Bleed Resistance
	["SI_DERIVEDSTATS16"] = { KelaSetBonusGroup.WEAPON, KelaSetBonusGroup.CRITICAL },  -- Weapon Critical
	["SI_DERIVEDSTATS20"] = { KelaSetBonusGroup.RESIST },                                -- Resistance
	["SI_DERIVEDSTATS22"] = { KelaSetBonusGroup.RESIST },                                -- Physical Resistance
	["SI_DERIVEDSTATS23"] = { KelaSetBonusGroup.SPELL, KelaSetBonusGroup.CRITICAL },   -- Spell Critical
	["SI_DERIVEDSTATS24"] = { KelaSetBonusGroup.RESIST },                                -- Critical Resistance
	["SI_DERIVEDSTATS25"] = { KelaSetBonusGroup.SPELL },                                 -- Spell Damage
	["SI_DERIVEDSTATS26"] = { KelaSetBonusGroup.RESIST },                                -- Spell Resistance
	["SI_DERIVEDSTATS27"] = { KelaSetBonusGroup.PENETRATION },                           -- Offensive Penetration
	["SI_DERIVEDSTATS28"] = { KelaSetBonusGroup.CRITICAL },                              -- Critical Chance
	["SI_DERIVEDSTATS29"] = { KelaSetBonusGroup.STAMINA },                               -- Maximum Stamina
	["SI_DERIVEDSTATS30"] = { KelaSetBonusGroup.STAMINA, KelaSetBonusGroup.RECOVERY },  -- Stamina Recovery
	["SI_DERIVEDSTATS31"] = { KelaSetBonusGroup.STAMINA, KelaSetBonusGroup.RECOVERY },  -- Stamina Recovery Idle
	["SI_DERIVEDSTATS32"] = { KelaSetBonusGroup.WEAPON },                                -- Miss
	["SI_DERIVEDSTATS33"] = { KelaSetBonusGroup.WEAPON, KelaSetBonusGroup.PENETRATION }, -- Physical Penetration
	["SI_DERIVEDSTATS34"] = { KelaSetBonusGroup.SPELL, KelaSetBonusGroup.PENETRATION },  -- Spell Penetration
	["SI_DERIVEDSTATS35"] = { KelaSetBonusGroup.WEAPON },                                -- Weapon Damage
	["SI_DERIVEDSTATS37"] = { KelaSetBonusGroup.RESIST },                                -- Generic Resistance
	["SI_DERIVEDSTATS38"] = { KelaSetBonusGroup.RESIST },                                -- Physical Resistance
	["SI_DERIVEDSTATS39"] = { KelaSetBonusGroup.RESIST },                                -- Flame Resistance
	["SI_DERIVEDSTATS40"] = { KelaSetBonusGroup.RESIST },                                -- Shock Resistance
	["SI_DERIVEDSTATS41"] = { KelaSetBonusGroup.RESIST },                                -- Oblivion Resistance
	["SI_DERIVEDSTATS42"] = { KelaSetBonusGroup.RESIST },                                -- Frost Resistance
	["SI_DERIVEDSTATS43"] = { KelaSetBonusGroup.RESIST },                                -- Earth Resistance
	["SI_DERIVEDSTATS44"] = { KelaSetBonusGroup.RESIST },                                -- Magic Resistance
	["SI_DERIVEDSTATS45"] = { KelaSetBonusGroup.RESIST },                                -- Drowning Resistance
	["SI_DERIVEDSTATS46"] = { KelaSetBonusGroup.RESIST },                                -- Disease Resistance
	["SI_DERIVEDSTATS47"] = { KelaSetBonusGroup.RESIST },                                -- Poison Resistance
}

-- Multi-part zones end in a roman numeral ("... I", "... II"); the part is not shown.
local function StripZonePart(zoneName)
	return zoneName:match("^(.-)%s+I+$") or zoneName
end

local function SetupDialogRow(control, data, ...)
	ZO_SharedGamepadEntry_OnSetup(control, data, ...)
	control.label:SetFont("ZoFontGamepad34")
end

local function ClearDialogTooltips()
	KelaPadUI.GamepadTooltips:ClearTooltip(KelaPadUI.TooltipType.LEFT_DIALOG)
	KelaPadUI.GamepadTooltips:ClearTooltip(KelaPadUI.TooltipType.COMPARE)
	KelaPadUI.GamepadTooltips:ClearTooltip(KelaPadUI.TooltipType.COMPARE2)
end

-- KelaPadUI.SetsList
local Kela_Sets_List = ZO_GamepadInteractiveSortFilterList:Subclass()

function Kela_Sets_List:New(...)
    return ZO_GamepadInteractiveSortFilterList.New(self, ...)
end

function Kela_Sets_List:Initialize(control)
    ZO_GamepadInteractiveSortFilterList.Initialize(self, control)
    self:SetEmptyText(GetString(KELA_SETS_LIST_EMPTYTEXT))
	ZO_ScrollList_AddDataType(self.list, KELA_LIST_DATA, KELA_LIST_TEMPLATE, 38, function(control, data) self:SetupKelaListEntry(control, data) end)
	self.comparedSetData = false
	self.showInfoTooltip = true
    self:SetupSort(KELA_LIST_ENTRY_SORT_KEYS, "setName", ZO_SORT_ORDER_UP)
	self:InitializeSetDialog()

	-- The two compare tooltips stand in a row to the right of the dialog's own.
	local tooltips = KelaPadUI.GamepadTooltips.tooltips
	local function AnchorRightOf(control, neighbor)
		control:ClearAnchors()
		control:SetAnchor(TOPLEFT, neighbor, TOPRIGHT, 0, 0)
		control:SetAnchor(BOTTOMLEFT, neighbor, BOTTOMRIGHT, 0, 0)
	end
	AnchorRightOf(tooltips.KPUI_GAMEPAD_COMPARE_TOOLTIP.control, tooltips.KPUI_GAMEPAD_LEFT_DIALOG_TOOLTIP.control)
	AnchorRightOf(tooltips.KPUI_GAMEPAD_COMPARE_TOOLTIP2.control, tooltips.KPUI_GAMEPAD_COMPARE_TOOLTIP.control)
end

function Kela_Sets_List:InitializeHeader()
    local contentHeaderData = 
    {
        titleText = "",
        data1HeaderText = "",
        data2HeaderText = "",
        data3HeaderText = "",
    }
    ZO_GamepadInteractiveSortFilterList.InitializeHeader(self, contentHeaderData)
end
function Kela_Sets_List:InitializeKeybinds()

    local keybindDescriptor =
    {
        alignment = KEYBIND_STRIP_ALIGN_LEFT,
        {
            alignment = KEYBIND_STRIP_ALIGN_LEFT,	
            name = GetString(SI_GAMEPAD_SELECT_OPTION),
			keybind = "UI_SHORTCUT_PRIMARY",
			visible = function()
					local data = ZO_ScrollList_GetSelectedData(self.list)
					if data then return data.setID ~= "" end
                end,
            callback = function()
					KEYBIND_STRIP:RemoveKeybindButtonGroup(self.keybindStripDescriptor)
					KelaPadUI.GamepadTooltips:ClearTooltip(KelaPadUI.TooltipType.RIGHT)
		            ZO_Dialogs_ShowPlatformDialog("KELA_SETS_LIST_DIALOG")
                end,
        },

        {
            alignment = KEYBIND_STRIP_ALIGN_RIGHT,	
            name = GetString(KELA_SETSKEY_COMPARE),
			keybind = "UI_SHORTCUT_SECONDARY",
			visible = function()
					local data = ZO_ScrollList_GetSelectedData(self.list)
					if data then return data.setID ~= "" end
                end,
            callback = function()
					local data = ZO_ScrollList_GetSelectedData(self.list)
					KelaPadUI.SetsList.comparedSetData = data
					KelaPadUI.GamepadTooltips:LayoutSetTooltip(KelaPadUI.TooltipType.RIGHT, data)	
					KEYBIND_STRIP:UpdateKeybindButtonGroup(self.keybindStripDescriptor)
                end,
        },
        {
            alignment = KEYBIND_STRIP_ALIGN_RIGHT,	
            name = GetString(KELA_SETSKEY_CLEARCOMPARE),
			keybind = "UI_SHORTCUT_QUATERNARY",
			visible = function()
					return KelaPadUI.SetsList.comparedSetData ~= false
                end,
            callback = function()
					local data = ZO_ScrollList_GetSelectedData(self.list)
					KelaPadUI.SetsList.comparedSetData = false
					KelaPadUI.GamepadTooltips:LayoutSetTooltip(KelaPadUI.TooltipType.RIGHT, data)	
					KEYBIND_STRIP:UpdateKeybindButtonGroup(self.keybindStripDescriptor)		
                end,
        },
        {
            alignment = KEYBIND_STRIP_ALIGN_CENTER,	
            name = GetString(KELA_SETSKEY_CLEARCOMPARE),
			keybind = "UI_SHORTCUT_LEFT_SHOULDER",
			ethereal = true,
			visible = function()
					return true
                end,
            callback = function()
					self:SetNextSortKey(false)
                end,
        },
        {
            alignment = KEYBIND_STRIP_ALIGN_CENTER,	
            name = GetString(KELA_SETSKEY_CLEARCOMPARE),
			keybind = "UI_SHORTCUT_RIGHT_SHOULDER",
			ethereal = true,
			visible = function()
					return true
                end,
            callback = function()
					self:SetNextSortKey(true)
				end,
        },
        {
            alignment = KEYBIND_STRIP_ALIGN_RIGHT,	
            name = function()
					if self.showInfoTooltip then
						return GetString(SI_WORLD_MAP_ACTION_HIDE_INFORMATION)
					else
						return GetString(SI_WORLD_MAP_ACTION_SHOW_INFORMATION)
					end
				end,
			keybind = "UI_SHORTCUT_RIGHT_STICK",
            callback = function()
					self.showInfoTooltip = not self.showInfoTooltip
					if self.showInfoTooltip then
						local data = ZO_ScrollList_GetSelectedData(self.list)
						if not data then data = KELA_LAST_SELECTED_DATA end
						self:OnSelectionChanged(nil, data)
					else
						KelaPadUI.GamepadTooltips:ClearTooltip(KelaPadUI.TooltipType.RIGHT)
					end
					KEYBIND_STRIP:UpdateKeybindButtonGroup(self.keybindStripDescriptor)		
				end,
        }		
    }
	
    ZO_Gamepad_AddBackNavigationKeybindDescriptorsWithSound(keybindDescriptor, GAME_NAVIGATION_TYPE_BUTTON, self:GetBackKeybindCallback())
    self:SetKeybindStripDescriptor(keybindDescriptor)
    ZO_GamepadInteractiveSortFilterList.InitializeKeybinds(self)

        local keybind  =
        -- clear search on the page
        {
            alignment = KEYBIND_STRIP_ALIGN_LEFT,	
            name = GetString(KELA_SETSKEY_CLEARSEARCH),
			keybind = "UI_SHORTCUT_TERTIARY",
			visible = function()
					return self:GetCurrentSearch() ~= ""
                end,
            callback = function()
					self:ClearFilterScrollList(true)
					self:UpdateKeybinds()
                end,
        }
	self:AddUniversalKeybind(keybind)
	
end
function Kela_Sets_List:GetBackKeybindCallback()
    return function()
		self:Deactivate()
		KelaPadUI.GamepadTooltips:ClearTooltip(KelaPadUI.TooltipType.RIGHT)
        KELA_SETS:ActivateCategories()
    end
end

-- Pans the world map to a set's location without touching the core pin
-- manager. Wayshrine rows pass a fast-travel node index; zone rows pass the
-- zone name, matched as plain text against the map's wayshrine names, with a
-- known wayshrine on the map as the fallback.
local function KelaPanToSetPin(pinName, nodeIndex)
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

function Kela_Sets_List:CreateMapPinRows(dialog)
	local data = ZO_ScrollList_GetSelectedData(self.list)
	if not data.canTeleport then return end

	local rows = dialog.info.parametricList
	local firstRow = true

	local function ShowOnMap(dialog)
		local target = dialog.entryList:GetTargetData()
		noChoiceOrToMap = true
		dialog.info.blockDialogReleaseOnPress = false
		SCENE_MANAGER:Push("gamepad_worldMap")
		zo_callLater(function()
			ZO_WorldMap_SetMapByIndex(target.mapIndex)
		end, 250)
		zo_callLater(function()
			KelaPanToSetPin(target.pinName, target.nodeIndex)
		end, 350)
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
				callback = ShowOnMap,
			},
		}
		firstRow = false
	end

	-- LibSets lists the same place several times in a row; one row each.
	local currentID
	if data.setWayshrinesTrue then
		for _, nodeIndex in ipairs(data.setWayshrines) do
			local zoneID = LibSets.GetWayshrinesZoneId(nodeIndex)
			local mapIndex = zoneID and GetMapIndexByZoneId(zoneID)
			if mapIndex and currentID ~= nodeIndex then
				local wayshrineName = select(2, GetFastTravelNodeInfo(nodeIndex))
				AddRow(zoneID, LibSets.GetZoneName(zoneID)..": "..wayshrineName, mapIndex, nodeIndex)
				currentID = nodeIndex
			end
		end
	elseif data.setZoneIds then
		for _, placeID in pairs(data.setZoneIds) do
			local placeName = LibSets.GetZoneName(placeID)
			local parentZoneID = GetParentZoneId(placeID)
			local parentName = LibSets.GetZoneName(parentZoneID)
			local isPartOfZone = placeName ~= parentName
			local zoneID = isPartOfZone and parentZoneID or placeID
			local mapIndex = GetMapIndexByZoneId(zoneID)
			if mapIndex and currentID ~= zoneID then
				AddRow(zoneID, isPartOfZone and parentName..": "..StripZonePart(placeName) or placeName, mapIndex, nil, placeName)
				currentID = zoneID
			end
		end
	end
end

function Kela_Sets_List:BuildSetsObtainableItemsData(dialog)
	local setID = ZO_ScrollList_GetSelectedData(self.list).setID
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
					noChoiceOrToMap = false			
					KEYBIND_STRIP:AddKeybindButtonGroup(KelaPadUI.SetsList.keybindStripDescriptor)
					local data = ZO_ScrollList_GetSelectedData(self.list)
					if data then KelaPadUI.GamepadTooltips:LayoutSetTooltip(KelaPadUI.TooltipType.RIGHT, data) end
				end
            end,
		},
    }
	table.insert(dialog.info.parametricList, listItem)
end

function Kela_Sets_List:CreateMultiSelectionSetsDropdown(basicType, multiSelectionText, dropdownData)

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
					KelaPadUI.RefreshGamepadDialogKeybinds("KELA_SETS_LIST_DIALOG")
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

function Kela_Sets_List:InitializeSetDialog()
	-- dialog
	self.dialogDropdowns = {}
	self.setIsBoundOnUp = false
	self.compareView = true	
	self.currentQualityDropdownIndex = 3
	
	-- drop-down lists
	self.itemsIDToChat = {}

	noChoiceOrToMap = false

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
		self.setDialog = dialog
		self.itemsIDToChat = {}
		self.DialogSetItemsTooltipOn = false
		self.dialogSetItemsDoOne = false
		self.itemTableDirty = false	
		noChoiceOrToMap = false	
		dialog.info.blockDialogReleaseOnPress = true
		dialog.info.parametricList = {}
		table.insert(dialog.info.parametricList, self.setItemQuallityEntry) 
		self:BuildSetsObtainableItemsData(dialog)
		
		self:CreateMapPinRows(dialog)
        dialog:setupFunc()
    end
	
	-- close lists when leaving the dialog unexpectedly
    local noChoiceCallback = function(dialog)
        noChoiceOrToMap = true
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

    KelaPadUI.RegisterGamepadDialog("KELA_SETS_LIST_DIALOG",
    {
        gamepadInfo =
        {
            dialogType = GAMEPAD_DIALOGS.PARAMETRIC,
        },
		title =
		{
			text = function(dialog)
						local data = ZO_ScrollList_GetSelectedData(KelaPadUI.SetsList.list)
						return colors.COLOR_WHITE:Colorize(data.setName)
					end,
		},
		mainText = 
		{
			text = 	function(dialog)
						local data = ZO_ScrollList_GetSelectedData(KelaPadUI.SetsList.list)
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
					noChoiceOrToMap = false			
					KEYBIND_STRIP:AddKeybindButtonGroup(KelaPadUI.SetsList.keybindStripDescriptor)
					local data = ZO_ScrollList_GetSelectedData(self.list)
					if data then KelaPadUI.GamepadTooltips:LayoutSetTooltip(KelaPadUI.TooltipType.RIGHT, data) end
                end,
            },
            resetFilterButton,
        },
        noChoiceCallback = noChoiceCallback,
    })
end


function Kela_Sets_List:InitializeSearchFilter()
    ZO_GamepadInteractiveSortFilterList.InitializeSearchFilter(self)
    ZO_EditDefaultText_Initialize(self.searchEdit, GetString(KELA_SETS_SEARCHFIELD_DEFAULTTEXT))
end

function Kela_Sets_List:InitializeDropdownFilter()
	ZO_GamepadInteractiveSortFilterList.InitializeDropdownFilter(self)
	-- The sets list has no dropdown filter; its filters are the Kela settings.
	-- Hide the base dropdown header and move the title's left edge to the header's left edge.
	self.filterControl:SetHidden(true)
	local TITLE_SEARCH_GAP = 10
	local titleControl = self.contentHeader:GetNamedChild("TitleContainerTitle")
	local titleContainer = self.contentHeader:GetNamedChild("TitleContainer")
	local searchControl = self.contentHeader:GetNamedChild("SearchFilter")
	titleControl:ClearAnchors()
	titleControl:SetAnchor(BOTTOMLEFT, titleContainer, BOTTOMLEFT, 0, 0)
	titleControl:SetAnchor(BOTTOMRIGHT, searchControl, BOTTOMLEFT, -TITLE_SEARCH_GAP, 0)
end

function Kela_Sets_List:FilterScrollList()
	self:MainFilterScrollList()
end

function Kela_Sets_List:MainFilterScrollList()
	local scrollData = ZO_ScrollList_GetDataList(self.list)
	ZO_ClearNumericallyIndexedTable(scrollData)

	local rows = self:GetMasterList()
	-- Keeps the sets `matches` accepts and returns the filter's name with how many are left.
	local function Narrow(name, matches)
		local kept = {}
		for _, data in ipairs(rows) do
			if matches(data) then
				kept[#kept + 1] = data
			end
		end
		rows = kept
		return name.." ("..#kept..")"
	end

	-- Applies one dropdown; nothing when it is on "all".
	local function ApplyDropdown(row)
		local choice = KELA_SETS.selected[row]
		return choice and Narrow(choice.name, function(data)
			return SETS_DROPDOWNS[row].matches(data, choice.value)
		end)
	end

	local header1Text = ApplyDropdown(1) or GetString(KELA_SETSSOURCE0).." ("..#rows..")"
	local filters = {}
	for row = 2, #SETS_DROPDOWNS do
		filters[#filters + 1] = ApplyDropdown(row)
	end
	local header3Text = #filters > 0 and GetString(KELA_SETSLIST_HEADER_FILTER)..table.concat(filters, ", ") or ""

	local header2Text = ""
	local searchTerm = self:GetCurrentSearch()
	if searchTerm ~= "" then
		local needle = zo_strlower(searchTerm)
		header2Text = GetString(KELA_SETSLIST_HEADER_SEARCH)..Narrow(searchTerm, function(data)
			for _, value in pairs(data) do
				if type(value) == "string" and zo_plainstrfind(zo_strlower(value), needle) then
					return true
				end
			end
			return false
		end)
	end

	for _, data in ipairs(rows) do
		table.insert(scrollData, ZO_ScrollList_CreateDataEntry(KELA_LIST_DATA, data))
	end

	ZO_SortFilterList.CommitScrollList(self)
	-- The filter menu's search row shows the current search text.
	KELA_SETS:GetMainList():RefreshVisible()
	
	self.contentHeaderData.data1HeaderText = header1Text
	self.contentHeaderData.data2HeaderText = header3Text
	self.contentHeaderData.data3HeaderText = header2Text
	ZO_GamepadGenericHeader_RefreshData(self.contentHeader, self.contentHeaderData)

end

function Kela_Sets_List:ClearFilterScrollList(onlySearch)
	if onlySearch then
		KelaPadUI.SetsList.searchEdit:SetText("")
	else	-- full reset
		KELA_SETS:ResetSelections()
		KelaPadUI.SetsList.searchEdit:SetText("")
		KelaPadUI.SetsList.list.currentSortKey = "setName"
		KelaPadUI.SetsList.list.currentSortOrder = ZO_SORT_ORDER_UP	
		KelaPadUI.SetsList.sortHeaderGroup:SelectHeaderByKey(KelaPadUI.SetsList.list.currentSortKey, false, true)	
	end
	self:MainFilterScrollList()		
	
	if self:IsActive() then
		local selectedData = ZO_ScrollList_GetSelectedData(self.list)
		if selectedData then
			-- make sure our selection is in view in case there was a large change from a filter
			local NO_CALLBACK = nil
			ZO_ScrollList_ScrollDataIntoView(self.list, ZO_ScrollList_GetSelectedDataIndex(self.list), NO_CALLBACK, ANIMATE_INSTANTLY)
		else
			-- if we've lost our selection and the panelFocalArea is active, then we want to
			-- AutoSelect the next appropriate entry
			ZO_ScrollList_AutoSelectData(self.list, ANIMATE_INSTANTLY)
		end			
	end
	
end


function Kela_Sets_List:SetupKelaListEntry(control, data)
    control.labelName:SetText(data.setName)
	control.labelObtainableItems:SetText(data.setObtainableItems)
	control.labelSetType:SetText(data.setTypeName)
	control.labelSource:SetText(data.setZoneNames)
	control.labelDLC:SetText(data.setDLCName)
end
-- sort-column selection
function Kela_Sets_List:SetNextSortKey(right)
	local curSortKey = KelaPadUI.SetsList.currentSortKey
	local nextIndex
	for i, k in pairs(KELA_LIST_ENTRY_SORT_KEYS["keysByIndex"]) do
		if k == curSortKey then 
			if right and i < 5 then
				nextIndex = i + 1
			elseif not right and i > 1 then
				nextIndex = i - 1
			end
			break
		end
	end
	if nextIndex then 
		KelaPadUI.SetsList.list.currentSortKey = KELA_LIST_ENTRY_SORT_KEYS["keysByIndex"][nextIndex]
		KelaPadUI.SetsList.list.currentSortOrder = ZO_SORT_ORDER_UP	
		KelaPadUI.SetsList.sortHeaderGroup:SelectHeaderByKey(KelaPadUI.SetsList.list.currentSortKey, false, true)	
	end
end

function Kela_Sets_List:SetMasterSetsList()

	if KelaSetsMasterListInitialized == true then return end
	
	local MasterList = {}
	-- Lower-cased derived-stat names, looked up once instead of per set bonus.
	local derivedStatNames = {}
	for k = 1, 50 do
		derivedStatNames[k] = zo_strlower(GetString("SI_DERIVEDSTATS", k))
	end
    ZO_ClearNumericallyIndexedTable(MasterList)
	local tableSetIDs = LibSets.GetAllSetIds()

	-- Reads LibSets' own table of what each set holds, so no item is built to find out.
	local function HasSlot(setID, equipTypes)
		for _, equipType in ipairs(equipTypes) do
			if LibSets.IsEquipTypeSet(setID, equipType) then
				return true
			end
		end
		return false
	end

	-- What a set is made of: plain text to sort by, the short and full colored text, the
	-- KelaSetObtainable values it counts as, and its bind type.
	local function GetSetTypeByKela(setID)
		local hasArmor = HasSlot(setID, SET_ARMOR_SLOTS)
		local hasWeapons = HasSlot(setID, SET_WEAPON_SLOTS)
		local hasJewelry = HasSlot(setID, SET_JEWELRY_SLOTS)
		local sortText, shortText, fullText = "", "", ""
		local obtainable = {}

		if hasArmor then
			sortText = GetString(KELA_SETSTYPE_ARMOR).." "
			shortText = colors.COLOR_WHITE:Colorize(GetString(KELA_SETSTYPE_ARMOR)).." "
			fullText = shortText
			local armorTypesOfSet = LibSets.GetSetArmorTypes(setID)
			local count = 0
			for _, armor in ipairs(SET_ARMOR_TYPES) do
				if armorTypesOfSet[armor.armorType] then
					sortText = sortText..GetString(armor.short)
					shortText = shortText..armor.color:Colorize(GetString(armor.short))
					fullText = fullText..(count > 0 and "/" or "")..armor.color:Colorize(GetString(armor.full))
					obtainable[#obtainable + 1] = armor.obtainable
					count = count + 1
				end
			end
			if count == #SET_ARMOR_TYPES then
				obtainable[#obtainable + 1] = KelaSetObtainable.ARMOR_COMPLECT
			end
		end

		local function AddPart(text, color, obtainableValue)
			local separator = shortText ~= "" and ", " or ""
			sortText = sortText..separator..text
			shortText = shortText..separator..color:Colorize(text)
			fullText = fullText..separator..color:Colorize(text)
			obtainable[#obtainable + 1] = obtainableValue
		end
		if hasWeapons then
			AddPart(GetString(KELA_SETSTYPE_WEAPON), colors.COLOR_GOLD,
				(hasArmor or hasJewelry) and KelaSetObtainable.WEAPON_INCOMPLECT or KelaSetObtainable.WEAPON)
		end
		if hasJewelry then
			AddPart(GetString(KELA_SETSTYPE_JEWELRY), colors.COLOR_VIOLET,
				(hasArmor or hasWeapons) and KelaSetObtainable.JEWELRY_INCOMPLECT or KelaSetObtainable.JEWELRY)
		end
		-- One item stands for the set's bind type: a jewelry piece, else a weapon, else armor.
		local slots = hasJewelry and SET_JEWELRY_SLOTS or hasWeapons and SET_WEAPON_SLOTS or SET_ARMOR_SLOTS
		local itemId = LibSets.GetSetItemId(setID, nil, slots)
		local bindType = itemId and GetItemLinkBindType(LibSets.buildItemLink(itemId, 370))
		return sortText, shortText, fullText, obtainable, bindType
	end

	if not tableSetIDs then 
		self:SetMasterList({})
	else
		for setID, isActive in pairs(tableSetIDs) do
			if isActive == true then
				local setData = LibSets.GetSetInfo(setID, true) -- item ids are not used here
				local setDLCID = setData.dlcId
				local setDLCName = LibSets.GetDLCName(setDLCID)
				local setSource = setData.setType
				-- LibSets lists a name only for the languages it has one for: fall back to English, then the id.
				local setName = LibSets.GetSetName(setID) or LibSets.GetSetName(setID, "en") or ("[" .. tostring(setID) .. "]")
				local setTraits = setData.traitsNeeded
				-- A table lists the pieces, each true when only veteran mode drops it.
				local setVeteran = setData.veteran
				if type(setVeteran) == "table" then
					setVeteran = ZO_IsElementInNonContiguousTable(setVeteran, true)
				end
				local setWayshrines = setData.wayshrines
				local setZoneIds = setData.zoneIds
				local setParentZonesTable = {}
				local setBonusesTable = {}
				local setDropMechanic = setData.dropMechanic
				local setTypeName
				local setTypeNameSort
				local setZoneNames
				local canTeleport
				local setWayshrinesTrue = false
				local setObtainableItemsSort, setObtainableItems, setObtainableItemsFull, setObtainableItemsTable, setBindType = GetSetTypeByKela(setID)
				if setBindType == 3 then setBindType = 1 end
				
				setTypeNameSort = LibSets.GetSetTypeName(setSource) or ""
				if setSource == LIBSETS_SETTYPE_CRAFTED then
					setTypeNameSort = setTypeNameSort.." ("..tostring(setTraits)..")"
				end
				local typeColor = SET_TYPE_COLORS[setSource]
				setTypeName = typeColor and typeColor:Colorize(setTypeNameSort) or setTypeNameSort

				if setVeteran then setName = setName.." ("..colors.COLOR_ORANGE:Colorize(GetString(KELA_SETS_VETERAN))..")" end				

				local itemID = LibSets.GetSetItemId(setID)
				local itemLink = LibSets.buildItemLink(itemID, 370)
				local setBonusesString = ""
				if itemLink then
					local _, _, numBonuses = GetItemLinkSetInfo(itemLink, false)
					for i=1, numBonuses do
						local _, bonusDescription = GetItemLinkSetBonusInfo(itemLink, false, i)
						-- for search
						if bonusDescription then
							setBonusesString = setBonusesString.."/"..bonusDescription
						end
						-- for filter
						local loweredBonus = bonusDescription and zo_strlower(bonusDescription) or ""
						for k, statName in ipairs(derivedStatNames) do
							local groups = DerivedStatsForBonusGroup["SI_DERIVEDSTATS"..k]
							if groups and statName ~= "" and zo_plainstrfind(loweredBonus, statName) then
								for _, group in ipairs(groups) do
									setBonusesTable[#setBonusesTable + 1] = group
								end
							end
						end
					end		
				end				

				if setZoneIds then
					for i, z in pairs(setZoneIds) do
						local parentZoneID = GetParentZoneId(z)
						if setSource ~= LIBSETS_SETTYPE_SPECIAL then
							local zAlliance = KelaPadUI.GetAlliance(z)
							local zIcon = GetAllianceSymbolIcon(zAlliance)
							local zName = LibSets.GetZoneName(z)
							local parentName = LibSets.GetZoneName(parentZoneID)
							local hasParent = false
							if zName ~= parentName then 
								hasParent = true
								local pAlliance = KelaPadUI.GetAlliance(parentZoneID)
								local pIcon = GetAllianceSymbolIcon(pAlliance)
								if pIcon then parentName = parentName..zo_iconFormat(pIcon, 24, 24) end
								zName = StripZonePart(zName).." ("..parentName..")"
							else
								if zIcon then zName = zName..zo_iconFormat(zIcon, 24, 24) end
							end
							if i == 1 then 
								setZoneNames = zName
							elseif not hasParent then
								if not zo_plainstrfind(setZoneNames, zName) then setZoneNames = setZoneNames..", "..zName end
							end
						end
						
						canTeleport = (GetMapIndexByZoneId(z) or GetMapIndexByZoneId(parentZoneID))

						
						setParentZonesTable[#setParentZonesTable + 1] = parentZoneID
						
					end	
				end
				
				
				-- for search
				local DMText
				local DMTextFull
				if setDropMechanic then 
					local count = 0
					for i, ID in pairs(setDropMechanic) do
						count = count + 1
						-- LibSets has no name for a drop mechanic it does not know in this language: skip it.
						local tooltipMechanic, tooltipMechanicFull = LibSets.GetDropMechanicName(ID)
						if tooltipMechanic == nil then
							count = count - 1
						elseif count == 1 then
							DMText = tooltipMechanic
							DMTextFull = colors.COLOR_BROWN:Colorize(tostring(count)..".  "..tostring(tooltipMechanicFull))
						else
							DMText = DMText..", "..tooltipMechanic
							DMTextFull = DMTextFull.."\n"..colors.COLOR_BROWN:Colorize(tostring(count)..".  "..tostring(tooltipMechanicFull))
						end
					end
				end					
			
				for i = 1, #setWayshrines do
					if setWayshrines[i] > 0 then
						setWayshrinesTrue = true
						break
					end
				end	
				
				local data = { 
				setID = setID,
				setName = setName,
				setDLCID = setDLCID,
				setDLCName = setDLCName,
				setSource = setSource,
				setObtainableItemsTable = setObtainableItemsTable,
				setBonusesTable = setBonusesTable,
				setBonusesString = setBonusesString,
				setObtainableItems = setObtainableItems,
				setObtainableItemsFull = setObtainableItemsFull,
				setObtainableItemsSort = setObtainableItemsSort,
				setTypeName = setTypeName,
				setTypeNameSort = setTypeNameSort,
				setTraits = setTraits,
				setVeteran = setVeteran,
				setBindType = setBindType,
				setWayshrinesTrue = setWayshrinesTrue,
				canTeleport = canTeleport,
				setWayshrines = setWayshrines,
				setZoneIds = setZoneIds,
				setParentZonesTable = setParentZonesTable,
				setZoneNames = setZoneNames,
				setDropMechanic = setDropMechanic,
				DMText = DMText,
				DMTextFull = DMTextFull,
				}
				MasterList[#MasterList + 1] = data
	
			end
		end
		table.sort(MasterList, function (a,b) return (string.lower(a["setName"]) < string.lower(b["setName"])) end)
		self:SetMasterList(MasterList)
		KelaSetsMasterListInitialized = true
    end
end

function Kela_Sets_List:OnSelectionChanged(oldData, newData)
    ZO_GamepadInteractiveSortFilterList.OnSelectionChanged(self, oldData, newData)
	if self.showInfoTooltip then
		if newData then
			KELA_LAST_SELECTED_DATA = ZO_ScrollList_GetSelectedData(self.list)
			KelaPadUI.GamepadTooltips:ClearTooltip(KelaPadUI.TooltipType.RIGHT)
			KelaPadUI.GamepadTooltips:LayoutSetTooltip(KelaPadUI.TooltipType.RIGHT, newData)		
			KEYBIND_STRIP:UpdateKeybindButtonGroup(self.keybindStripDescriptor)
		else
			KelaPadUI.GamepadTooltips:ClearTooltip(KelaPadUI.TooltipType.RIGHT)
		end
	end
end


---KELA_SETS---------------------------------------------------------------
---------------------------------------------------------------------------
function Kela_Sets:New(...)
    local object = ZO_Object.New(self)
    object:Initialize(...)
    return object
end

function Kela_Sets:Initialize(control)
	self.selected = {} -- the chosen entry of each dropdown that is not on "all"
	self.dropdowns = {}
    KELA_SETS_SCENE = ZO_Scene:New("kelaSets", SCENE_MANAGER)
    ZO_Gamepad_ParametricList_Screen.Initialize(self, control, ZO_GAMEPAD_HEADER_TABBAR_DONT_CREATE, nil, KELA_SETS_SCENE)
    local kelaSetsFragment = ZO_FadeSceneFragment:New(control)
    KELA_SETS_SCENE:AddFragment(kelaSetsFragment)
    self.headerData = {
        titleText = GetString(KELA_MAINMENU_SETS),
    }
    ZO_GamepadGenericHeader_Refresh(self.header, self.headerData)
    local list = self:GetMainList()
    list:SetHandleDynamicViewProperties(true)
end

function Kela_Sets:InitializeKeybindStripDescriptors()
    self.keybindStripDescriptor =
    {
        alignment = KEYBIND_STRIP_ALIGN_LEFT,
        -- Select
        {
			alignment = KEYBIND_STRIP_ALIGN_LEFT,
            name = GetString(SI_GAMEPAD_SELECT_OPTION),
            keybind = "UI_SHORTCUT_PRIMARY",
            callback = function()
					local targetData = self:GetMainList():GetTargetData()
					local row = targetData and targetData.row
					if row == KELA_SETS_ROW_SEARCH then
						local editBox = targetData.editBoxControl
						if editBox then
							if editBox:HasFocus() then
								editBox:LoseFocus()
							else
								editBox:TakeFocus()
							end
						end
					elseif row then
						self:ActivateSetsDropdown(row)
					end	
					KEYBIND_STRIP:UpdateKeybindButtonGroup(self.keybindStripDescriptor)
                end,
        },
        -- Clear filter
        {
            alignment = KEYBIND_STRIP_ALIGN_LEFT,	
            name = GetString(KELA_SETSKEY_CLEARFILTER),
			keybind = "UI_SHORTCUT_TERTIARY",
			visible = function()
					return next(self.selected) ~= nil or KelaPadUI.SetsList:GetCurrentSearch() ~= ""
                end,
            callback = function()
					KelaPadUI.SetsList:ClearFilterScrollList()
				    KEYBIND_STRIP:UpdateKeybindButtonGroup(self.keybindStripDescriptor)
                end,
        },
        -- Activate list
        {
            alignment = KEYBIND_STRIP_ALIGN_CENTER,	
            name = GetString(KELA_SETSKEY_VIEW),
			keybind = "UI_SHORTCUT_INPUT_RIGHT",
            callback = function()
					self:ActivateSetsList()
                end,
        },
    }
    ZO_Gamepad_AddBackNavigationKeybindDescriptors(self.keybindStripDescriptor, GAME_NAVIGATION_TYPE_BUTTON)
    ZO_Gamepad_AddListTriggerKeybindDescriptors(self.keybindStripDescriptor, self:GetMainList())
end

-- jump to the last selected list entry
local GetDataTypeInfo
do
    local advanceCursorOperation = ZO_ScrollList_AdvanceCursor_Operation:New()
    local lineBreakOperation = ZO_ScrollList_LineBreak_Operation:New()

    function GetDataTypeInfo(self, typeId)
        if typeId == ZO_SCROLL_LIST_OPERATION_ADVANCE_CURSOR then
            return advanceCursorOperation
        elseif typeId == ZO_SCROLL_LIST_OPERATION_LINE_BREAK then
            return lineBreakOperation
        end
    
        return self.dataTypes[typeId]
    end
end
local function CanSelectData(self, index)
    local dataEntry = self.data[index]
    if dataEntry == nil then
        return false
    end
    local dataTypeInfo = GetDataTypeInfo(self, dataEntry.typeId)
    return dataTypeInfo.selectable
end
local function Kela_TrySelectLastData(self, onScrollCompleteCallback, shouldAnimateInstantly)
	for i = #self.data, 1, -1 do
        if CanSelectData(self, i) and (KELA_LAST_SELECTED_DATA == self.data[i].data)then
            ZO_ScrollList_SelectDataAndScrollIntoView(self, self.data[i].data, onScrollCompleteCallback, false)
            return true
        end
    end
    return false
end
---------------------------------------------------

function Kela_Sets:ActivateSetsList()
	KelaPadUI.GamepadTooltips:ClearTooltip(KelaPadUI.TooltipType.LEFT_DIALOG)	
    KELA_SETS:DeactivateCurrentList()
	KEYBIND_STRIP:RemoveKeybindButtonGroup(self.keybindStripDescriptor)
	Kela_TrySelectLastData(KelaPadUI.SetsList.list)
    KelaPadUI.SetsList:Activate()	
end
function Kela_Sets:ActivateCategories()
	KEYBIND_STRIP:AddKeybindButtonGroup(self.keybindStripDescriptor)
    self:ActivateCurrentList()
end

function Kela_Sets:ActivateMainList()
    local mainList = self:GetMainList()
    if not mainList:IsActive() then
        mainList:Activate()
        KEYBIND_STRIP:AddKeybindButtonGroup(self.keybindStripDescriptor)
    end
end
function Kela_Sets:DeactivateMainList()
    local mainList = self:GetMainList()
	if mainList:IsActive() then
        mainList:Deactivate()
        local selectedControl = mainList:GetSelectedControl()
        if selectedControl and selectedControl.pointLimitedSpinner then
            selectedControl.pointLimitedSpinner:SetActive(false)
        end
        KEYBIND_STRIP:RemoveKeybindButtonGroup(self.keybindStripDescriptor)
    end
end
function Kela_Sets:ActivateSetsDropdown(row)
	local dropdown = self.dropdowns[row]
	if dropdown then
		self:DeactivateMainList()
		dropdown:Activate()
		dropdown:SetHighlightedItem(self.selected[row] and self.selected[row].position or 1)
	end
end
function Kela_Sets:OnDropdownDeactivated()
    self:ActivateMainList()
end
function Kela_Sets:ResetSelections()
	ZO_ClearTable(self.selected)
	for _, dropdown in ipairs(self.dropdowns) do
		dropdown:SelectItemByIndex(1, true)
	end
end
-- The choices never change during a session, so each dropdown's entries are built once and
-- re-added on every row setup.
local dropdownEntryCache = {}

local function BuildDropdownEntries(row)
	local entries = {}
	local function OnSelected(comboBox, name, entry, selectionChange)
		if selectionChange then
			KELA_SETS.selected[row] = entry.position > 1 and entry or nil
			KelaPadUI.SetsList:MainFilterScrollList()
		end
	end
	local function Add(name, value)
		local entry = ZO_ComboBox:CreateItemEntry(tostring(name), OnSelected, ZO_COMBOBOX_SUPRESS_UPDATE)
		entry.value = value
		entry.position = #entries + 1
		entries[entry.position] = entry
	end
	Add(GetString(SETS_DROPDOWNS[row].all))
	SETS_DROPDOWNS[row].addChoices(Add)
	return entries
end

local function SetsDropdown_Setup(control, data, selected, ...)
	ZO_SharedGamepadEntry_OnSetup(control, data, selected, ...)
	local row = data.row
	local dropdown = control.dropdown
	KELA_SETS.dropdowns[row] = dropdown
	dropdown:SetSortsItems(false)
	dropdown:ClearItems()
	local entries = dropdownEntryCache[row]
	if not entries then
		entries = BuildDropdownEntries(row)
		dropdownEntryCache[row] = entries
	end
	for _, entry in ipairs(entries) do
		dropdown:AddItem(entry)
	end
	dropdown:UpdateItems()
	dropdown:SetSelectedItemText((KELA_SETS.selected[row] or entries[1]).name)
	dropdown:SetDeactivatedCallback(KELA_SETS.OnDropdownDeactivated, KELA_SETS)
	dropdown:SetSelectedItemTextColor(selected)
end

-- The search row edits the same text as the set list's own search box, so
-- both stay in step and the existing search filter (set names, bonus text,
-- zones, DLC) applies. The list refilters when editing finishes.
local function KelaSetsSearchField_Setup(control, data, selected, reselectingDuringRebuild, enabled, active)
	control.highlight:SetHidden(not selected)
	local editBox = control.editBoxControl
	data.editBoxControl = editBox
	editBox:SetDefaultText(GetString(KELA_SETS_SEARCHFIELD_DEFAULTTEXT))
	editBox.focusLostCallback = function(edit)
		local text = edit:GetText()
		if text ~= KelaPadUI.SetsList:GetCurrentSearch() then
			KelaPadUI.SetsList.searchEdit:SetText(text)
			KelaPadUI.SetsList:MainFilterScrollList()
		end
		KEYBIND_STRIP:UpdateKeybindButtonGroup(KELA_SETS.keybindStripDescriptor)
	end
	local current = KelaPadUI.SetsList:GetCurrentSearch()
	if editBox:GetText() ~= current then
		editBox:SetText(current)
	end
end

function Kela_Sets:PopulateList()
	local list = self:GetMainList()
	list:Clear()

	local function AddRow(row, header, template)
		local data = ZO_GamepadEntryData:New("")
		data.row = row
		data:SetHeader(GetString(header))
		list:AddEntryWithHeader(template, data)
		return data
	end
	list:AddDataTemplateWithHeader("ZO_GamepadTextFieldItem", KelaSetsSearchField_Setup, ZO_GamepadMenuEntryTemplateParametricListFunction, nil, "ZO_GamepadMenuEntryHeaderTemplate")
	local searchData = AddRow(KELA_SETS_ROW_SEARCH, KELA_SETS_SEARCHFIELD_DEFAULTTEXT, "ZO_GamepadTextFieldItem")
	searchData.narrationText = ZO_GetDefaultParametricListEditBoxNarrationText
	for row, def in ipairs(SETS_DROPDOWNS) do
		list:AddDataTemplateWithHeader(def.template, SetsDropdown_Setup, ZO_GamepadMenuEntryTemplateParametricListFunction, nil, "ZO_GamepadMenuEntryHeaderTemplate")
		AddRow(row, def.header, def.template)
	end
	list:Commit()
end

function Kela_Sets:OnSelectionChanged(list, selectedData, oldSelectedData)
     KEYBIND_STRIP:UpdateKeybindButtonGroup(self.keybindStripDescriptor)
end

function Kela_Sets:OnShowing()
    ZO_Gamepad_ParametricList_Screen.OnShowing(self)
	if KelaSetsMasterListInitialized == false then KelaPadUI.SetsList:SetMasterSetsList() end

	if KELA_SETS_FIRST_SHOW then 
		KelaPadUI.SetsList:Deactivate()
		KelaPadUI.SetsList:MainFilterScrollList()	
		KELA_SETS_FIRST_SHOW = false
	end

	if noChoiceOrToMap then
		self:ActivateSetsList()
		noChoiceOrToMap = false
	end

	KEYBIND_STRIP:UpdateKeybindButtonGroup(self.keybindStripDescriptor)

end

function Kela_Sets:OnHiding()

	KelaPadUI.GamepadTooltips:ClearTooltip(KelaPadUI.TooltipType.LEFT_DIALOG)	

	-- close drop-down lists
	for _, dropdown in pairs(self.dropdowns) do
		if dropdown:IsActive() then
			local BLOCK_CALLBACK = true
			dropdown:Deactivate(BLOCK_CALLBACK)
		end
	end
	KELA_SETS:Deactivate()
    KEYBIND_STRIP:RemoveKeybindButtonGroup(KELA_SETS.keybindStripDescriptor)
	KelaPadUI.SetsList:Deactivate()
    KEYBIND_STRIP:RemoveKeybindButtonGroup(KelaPadUI.SetsList.keybindStripDescriptor)
end
function Kela_Sets:PerformUpdate()
    self:PopulateList()
    KEYBIND_STRIP:UpdateKeybindButtonGroup(self.keybindStripDescriptor)
    self.headerData.titleText = GetString(KELA_MAINMENU_SETS)
    ZO_GamepadGenericHeader_Refresh(self.header, self.headerData)
end

-- XML Functions: called by name from the <OnInitialized> bodies in the sets XML files.
function KelaPadUI.SetsOnInitialize(control)
    KELA_SETS = Kela_Sets:New(control)
	SYSTEMS:RegisterGamepadObject("kelaSets", KELA_SETS)
end

function KelaPadUI.SetsListOnInitialize(control)
    KelaPadUI.SetsList = Kela_Sets_List:New(control)
end
