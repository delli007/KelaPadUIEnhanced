-- The Join link at the end of a Group Finder chat notification. The link works with the mouse in the
-- chat window, and from the gamepad chat screen, where a button for it shows on the selected line.
--
-- A group can only be joined from the results of the latest search, so the link searches again,
-- finds the group by its leader and category, and asks before anything is sent. The question has a
-- dialog of its own: the game's would build its shared dialog buttons from add-on code
-- (see kpui_core/kpui_dialogs.lua).

local KelaPadUI = KelaPadUI

local Search = KelaPadUI.GroupFinderSearch

KelaPadUI.GroupFinderJoin = {}
local Join = KelaPadUI.GroupFinderJoin

local LINK_TYPE = "kpuigroup"
local LINK_PATTERN = "|H%d:" .. LINK_TYPE .. ":(.-)|h%[?(.-)%]?|h"
local JOIN_DIALOG = "KELA_GROUP_FINDER_JOIN"
-- The game allows a search every 3 seconds, and one can be under way when the link is used.
local RETRY_MS = 500
local GIVE_UP_MS = 15000

-- [link id] = { category, leader, filters }. The id holds the time, so a link from before a reload
-- (some chat add-ons bring old lines back) never opens another group.
local offers = {}
local numOffers = 0
-- True from the use of a link until the group was found or not.
local isLooking = false

local function ShowError(result)
	ZO_Alert(UI_ALERT_CATEGORY_ALERT, SOUNDS.GENERAL_ALERT_ERROR, GetString("SI_GROUPFINDERACTIONRESULT", result))
end

-- The link for one group, "[Join]" or "[Apply]" as the game's own button says.
function Join.CreateLink(group)
	numOffers = numOffers + 1
	local id = string.format("%d_%d", GetTimeStamp(), numOffers)
	offers[id] = { category = group.category, leader = group.leader, filters = group.filters }
	local text = GetString(group.autoAccept and SI_GROUP_FINDER_JOIN_KEYBIND or SI_GROUP_FINDER_APPLY_KEYBIND)
	return ZO_LinkHandler_CreateLink(text, nil, LINK_TYPE, id)
end

-- While true no other search may start: it would replace the results the dialog's group is in.
function Join.IsBusy()
	return isLooking or ZO_Dialogs_IsShowing(JOIN_DIALOG)
end

-- ---------------------------------------------------------------------------
-- Finding the group again
-- ---------------------------------------------------------------------------

local function OnSearchDone(offer, result)
	isLooking = false
	if result ~= GROUP_FINDER_ACTION_RESULT_SUCCESS then
		-- The game shows its own message for a failed search, but not for one that never answered.
		if not result then
			ShowError(GROUP_FINDER_ACTION_RESULT_FAILED_REQUEST_TIMEOUT)
		end
		return
	end
	for index = 1, GetGroupFinderSearchNumListings() do
		if GetGroupFinderSearchListingLeaderDisplayNameByIndex(index) == offer.leader
			and GetGroupFinderSearchListingCategoryByIndex(index) == offer.category then
			local joinability = GetGroupFinderSearchListingJoinabilityResult(index)
			if joinability == GROUP_FINDER_ACTION_RESULT_SUCCESS then
				ZO_Dialogs_ShowGamepadDialog(JOIN_DIALOG, { listing = ZO_GroupListingSearchData:New(index) })
			else
				ShowError(joinability)
			end
			return
		end
	end
	ShowError(GROUP_FINDER_ACTION_RESULT_FAILED_LISTING_NOT_AVAILABLE)
end

local function TryFind(offer, startedMs)
	local started, reason = Search.Start(offer.filters, function(result)
		OnSearchDone(offer, result)
	end)
	if started then
		return
	end
	local canWait = reason == "cooldown" or reason == "searching"
	if canWait and GetGameTimeMilliseconds() - startedMs < GIVE_UP_MS then
		zo_callLater(function()
			TryFind(offer, startedMs)
		end, RETRY_MS)
		return
	end
	isLooking = false
	ShowError(GROUP_FINDER_ACTION_RESULT_FAILED)
end

local function OpenOffer(id)
	if Join.IsBusy() then
		return
	end
	local offer = offers[id]
	if not offer then
		ShowError(GROUP_FINDER_ACTION_RESULT_FAILED_LISTING_NOT_AVAILABLE)
		return
	end
	isLooking = true
	ZO_Alert(UI_ALERT_CATEGORY_ALERT, nil, GetString(KELA_GROUP_FINDER_JOIN_LOOKING))
	TryFind(offer, GetGameTimeMilliseconds())
end

-- ---------------------------------------------------------------------------
-- The question before joining
-- ---------------------------------------------------------------------------

-- The game's own texts, for a group that takes everyone and for one whose leader decides.
local JOIN_TEXTS =
{
	title = SI_GROUP_FINDER_JOIN_DIALOG_TITLE,
	question = SI_GROUP_FINDER_JOIN_DIALOG_DESCRIPTION_FORMATTER,
	leavesGroup = SI_GROUP_FINDER_JOIN_DIALOG_CURRENT_GROUP_TEXT,
}
local APPLY_TEXTS =
{
	title = SI_GROUP_FINDER_APPLY_DIALOG_TITLE,
	question = SI_GROUP_FINDER_APPLY_DIALOG_DESCRIPTION_FORMATTER,
	leavesGroup = SI_GROUP_FINDER_APPLY_DIALOG_CURRENT_GROUP_TEXT,
}

local function GetTexts(dialog)
	return dialog.data.listing:DoesGroupAutoAcceptRequests() and JOIN_TEXTS or APPLY_TEXTS
end

local function RegisterJoinDialog()
	local inviteCode = ""
	local message = ""

	local function EditRow(template, prepare, getText, setText, isVisible)
		return
		{
			template = template,
			templateData =
			{
				setup = function(control, data, selected)
					local edit = control.editBoxControl
					control.highlight:SetHidden(not selected)
					edit.textChangedCallback = function(changedEdit)
						setText(changedEdit:GetText())
					end
					data.control = control
					prepare(edit)
					edit:SetText(getText())
				end,
				visible = isVisible,
				callback = function(dialog)
					local control = dialog.entryList:GetTargetControl()
					if control then
						control.editBoxControl:TakeFocus()
					end
				end,
				narrationText = ZO_GetDefaultParametricListEditBoxNarrationText,
			},
		}
	end

	local function Send(dialog)
		local listing = dialog.data.listing
		local needsCode = listing:DoesGroupRequireInviteCode()
		if needsCode and inviteCode == "" then
			ShowError(GROUP_FINDER_ACTION_RESULT_FAILED_INCORRECT_INVITE_CODE)
			return
		end
		local result
		if needsCode then
			result = RequestApplyToGroupListing(listing:GetListingIndex(), message, tonumber(inviteCode))
		else
			result = RequestApplyToGroupListing(listing:GetListingIndex(), message)
		end
		if result == GROUP_FINDER_ACTION_RESULT_SUCCESS then
			ZO_Alert(UI_ALERT_CATEGORY_ALERT, nil, string.format(GetString(KELA_GROUP_FINDER_JOIN_SENT), listing:GetOwnerDisplayName()))
		else
			ShowError(result)
		end
		-- A wrong code can be corrected.
		if result ~= GROUP_FINDER_ACTION_RESULT_FAILED_INCORRECT_INVITE_CODE then
			ZO_Dialogs_ReleaseDialogOnButtonPress(JOIN_DIALOG)
		end
	end

	KelaPadUI.RegisterGamepadDialog(JOIN_DIALOG,
	{
		gamepadInfo = { dialogType = GAMEPAD_DIALOGS.PARAMETRIC },
		blockDialogReleaseOnPress = true,
		title =
		{
			text = function(dialog)
				return GetTexts(dialog).title
			end,
		},
		mainText =
		{
			text = function(dialog)
				local listing = dialog.data.listing
				return zo_strformat(GetTexts(dialog).question, ZO_SELECTED_TEXT:Colorize(EscapeMarkup(listing:GetTitle(), ALLOW_MARKUP_TYPE_NONE)))
			end,
		},
		warning =
		{
			text = function(dialog)
				if IsUnitGrouped("player") then
					return GetString(GetTexts(dialog).leavesGroup)
				elseif HasGroupListingForUserType(GROUP_FINDER_GROUP_LISTING_USER_TYPE_APPLIED_TO_GROUP_LISTING) then
					return GetString(SI_GROUP_FINDER_APPLY_JOIN_DIALOG_PENDING_APPLICATION_TEXT)
				end
				return ""
			end,
		},
		setup = function(dialog)
			inviteCode = ""
			message = ""
			dialog:setupFunc()
		end,
		parametricList =
		{
			EditRow("ZO_GroupFinder_InviteCode_EditBox_Gamepad", function(edit)
				edit:SetDefaultText(GetString(SI_GROUP_FINDER_APPLY_JOIN_DIALOG_INVITE_CODE_DEFAULT_TEXT))
			end, function()
				return inviteCode
			end, function(text)
				inviteCode = text
			end, function(dialog)
				return dialog.data.listing:DoesGroupRequireInviteCode()
			end),
			EditRow("ZO_Gamepad_GenericDialog_Parametric_TextFieldItem_Multiline", function(edit)
				edit:SetDefaultText(GetString(SI_GROUP_FINDER_APPLY_DIALOG_OPTIONAL_MESSAGE_DEFAULT_TEXT))
				edit:SetMaxInputChars(GROUP_FINDER_GROUP_LISTING_APPLICATION_MESSAGE_MAX_LENGTH)
			end, function()
				return message
			end, function(text)
				message = text
			end, function(dialog)
				return not dialog.data.listing:DoesGroupAutoAcceptRequests()
			end),
			{
				template = "ZO_GamepadTextFieldSubmitItem",
				templateData =
				{
					text = GetString(SI_DIALOG_CONFIRM),
					setup = ZO_SharedGamepadEntry_OnSetup,
					callback = Send,
				},
			},
		},
		buttons = KelaPadUI.ParametricSelectBackButtons(JOIN_DIALOG),
	})
end

-- ---------------------------------------------------------------------------
-- Using the link
-- ---------------------------------------------------------------------------

local function OnLinkClicked(_, button, _, _, linkType, id)
	if linkType ~= LINK_TYPE then
		return
	end
	if button == MOUSE_BUTTON_INDEX_LEFT then
		OpenOffer(id)
	end
	-- Handled, so the game does not look for a tooltip for it.
	return true
end

-- The gamepad chat screen offers no button for an add-on's link, so the selected line gets one.
local function SetupChatScreen()
	local selectedId, selectedText = nil, nil
	local isAdded = false
	local keybinds =
	{
		alignment = KEYBIND_STRIP_ALIGN_LEFT,
		{
			name = function()
				return selectedText or ""
			end,
			keybind = "UI_SHORTCUT_TERTIARY",
			callback = function()
				OpenOffer(selectedId)
			end,
		},
	}

	local function SetSelected(id, text)
		selectedId, selectedText = id, text
		if id and isAdded then
			KEYBIND_STRIP:UpdateKeybindButtonGroup(keybinds)
		elseif id then
			KEYBIND_STRIP:AddKeybindButtonGroup(keybinds)
			isAdded = true
		elseif isAdded then
			KEYBIND_STRIP:RemoveKeybindButtonGroup(keybinds)
			isAdded = false
		end
	end

	-- The game calls this when the selected line changes and when the list of lines gets the focus.
	SecurePostHook(ZO_ChatMenu_Gamepad, "RefreshTooltip", function(self, targetData)
		local data = targetData or self.list:GetTargetData()
		local id, text
		if data and type(data.text) == "string" and self.scene:GetState() == SCENE_SHOWN and self.chatEntryPanelFocalArea:IsFocused() then
			id, text = zo_strmatch(data.text, LINK_PATTERN)
		end
		SetSelected(id, text)
	end)
	SecurePostHook(ZO_ChatMenu_Gamepad, "OnChatEntryPanelDeactivated", function()
		SetSelected(nil, nil)
	end)
end

function Join.Setup()
	RegisterJoinDialog()
	SetupChatScreen()
	LINK_HANDLER:RegisterCallback(LINK_HANDLER.LINK_CLICKED_EVENT, OnLinkClicked)
	LINK_HANDLER:RegisterCallback(LINK_HANDLER.LINK_MOUSE_UP_EVENT, OnLinkClicked)
end
