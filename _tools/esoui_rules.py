#!/usr/bin/env python3
"""Check KelaPadUI Enhanced against ESOUI's add-on rules and best practices.

ESOUI asks every add-on to follow "Please read: Before you release a new/update
your addons (rules & best practice)" (https://www.esoui.com/forums/showthread.php?t=10790).
A moderator reviewed this add-on against it and reported leaking globals and
other problems; docs/ESOUI_RULES.md records its decisions.
This script turns the checkable parts into checks, so they hold on every change:

Rules (errors; the audit fails on them, so CI and the release workflow do too):
  manifest      every DependsOn has a >= minimum version; at most two
                APIVersion values; saved variables named after the add-on
  description   AI disclosure first in README.md; a "Requires:" line naming
                every DependsOn before the first section; a Credits section
                naming every source in CREDITED_SOURCES
  chat          chat output only where CHAT_OUTPUT_ALLOWED says why (no
                "add-on loaded" messages); nothing sends chat for the player
  libraries     no LibStub, no bundled libraries (a sub-folder with its own
                manifest)
  filters       high-frequency events (combat, effects, inventory, power) are
                registered with AddFilterForEvent, in one call per namespace
  hooks         a hook on a game object whose class is global goes on the
                class instead (needs the local esoui-sourcecode copy; skipped
                without it)
  xml           an attribute the base game never sets on an element (the
                schema check the moderator's XSD run makes; needs the local
                esoui-sourcecode copy, skipped without it)
  prehooks      every file that uses ZO_PreHook says why it is needed (a pre-hook
                that returns true skips the game's own method, which breaks when
                the game changes it; a post-hook cannot)
  handlers      every function an XML body calls is defined: KelaPadUI.X at the
                top level of shipped Lua, listed in the manifest before the XML
                file that calls it; any other name in shipped Lua or the base game

Best practices (warnings; reported, never fatal):
  credits       a code comment that names another add-on as a source while
                README.md's Credits do not mention it
  keybinds      more than a few keybinds (the game allows 100 in total)
  slash         SLASH_COMMANDS set when the file loads, not from a function
  filtered_events  an event with an engine filter registered without one
                (interface settings), and a bag-filtered inventory callback
                that still compares the bag id
  saved         an account-wide saved variable not listed with its reason
  dds           a texture not DXT5 or DXT3 unless listed with its reason
  pcall         a file that uses pcall() without a listed reason
  replaced      a base-game tooltip method this add-on replaces whose body in the game has
                changed since the replacement was last reconciled with it
  base_guards   an existence test on a global the base game defines at load
  unknown_names a ZO_ or SI_ name the base game source and docs do not contain
  fonts         a font name the base game XML and Lua do not contain
  local_alias   a file that uses KelaPadUI. without a local alias first

The source-based checks read the local esoui-sourcecode copy and the API
documentation next to the add-on folder; without them each reports one
"skipped" warning, as CI does.

Globals are checked by _tools/lua_names.py (one global table, KelaPadUI); the
report includes its per-file list when Node.js is available.

Usage:
    python _tools/esoui_rules.py                 # run the checks, exit 1 on errors
    python _tools/esoui_rules.py --report        # Markdown report on stdout
    python _tools/esoui_rules.py --report --out .factory/esoui-report.md

Development helper only; ESO does not load it.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import struct
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ADDON_NAME = ROOT.name
MANIFEST = ROOT / f"{ADDON_NAME}.txt"
README = ROOT / "README.md"
ADDONS = ROOT.parent
ESO_SOURCE = ROOT.parents[2] / "esoui-sourcecode" / "esoui"
RULES_URL = "https://www.esoui.com/forums/showthread.php?t=10790"

# Paths never shipped or loaded; skipped by every check.
SKIP_PARTS = {"_tools", "docs", ".git", ".github", ".claude", ".factory", "dist", "__pycache__"}

# Saved variables other than "<ADDON_NAME>_SV", with the reason they are declared.
LEGACY_SAVED_VARIABLES = {
    "kpuiSavedVariables": "pre-3.0.2 name, shared with the original KelaPadUI; still declared so "
                          "MigrateSavedVariables in KelaPadUI.lua can move it on the first load",
}

# Every source the add-on takes code, data or a method from. README.md's Credits
# section must name each (text matched case-insensitively). Add an entry here in
# the same change that starts using a new source.
CREDITED_SOURCES = {
    "original add-on": "KelaPadUI by @rkirgizov",
    "LibSets": "LibSets",
    "LibCombat / Combat Metrics": "Combat Metrics",
    "HodorReflexes buff ids": "HodorReflexes",
    "Advanced Synergy cooldown ids": "Advanced Synergy",
    "Code's Combat Alerts dungeon test": "Code's Combat Alerts",
    "CrutchAlerts dungeon test and arena ids": "CrutchAlerts",
    "Raidificator arena ids": "Raidificator",
    "Pithka's Achievement Tracker trial data": "Pithka's Achievement Tracker",
    "PotionMaker trait grouping": "PotionMaker",
    "UESP antiquity data": "UESP",
    "UESP licence": "CC BY-SA 2.5",
}

# Files allowed to print to the player's own chat window, and why. Chat output
# must be the answer to something the player asked for, or behind a setting.
CHAT_OUTPUT_ALLOWED = {
    "kpui_core/kpui_diag.lua": "answers /keladiag",
    "kpui_features/dungeon_finder/kpui_dungeon_finder.lua": "answers /pledges",
    "kpui_features/companion/kpui_companion.lua": "rapport lines, behind the Rapport changes in chat setting (7424)",
    "kpui_features/kpui_tome_claim.lua": "one line per claimed Tome challenge, behind the Auto-claim Tome challenges setting (7427)",
    "kpui_features/groupfinder/kpui_group_finder_alerts.lua": "one line per new watched group, behind the Chat message switch on the Group Finder's Notifications screen",
    "kpui_features/kpui_chat_tools.lua": "help for the trial-link chat command, shown when the player types an unknown trial",
}

# Add-ons a comment names without the add-on taking anything from them.
NAMED_NOT_SOURCES = {
    "LibGroupBroadcast": "named in kpui_group_menu_fix.lua as the add-on whose events trigger a base-game bug",
}

# Events that fire many times a second in combat or while looting.
HOT_EVENTS = {
    "EVENT_COMBAT_EVENT", "EVENT_EFFECT_CHANGED", "EVENT_INVENTORY_SINGLE_SLOT_UPDATE", "EVENT_POWER_UPDATE",
}

# Phrases in a comment that say the code or data came from somewhere.
SOURCE_PHRASES = re.compile(r"\b(?:from|taken from|derived from|follows|read from|ids? from|copied from|based on)\b", re.I)

MAX_KEYBINDS = 5

HOOK_CALL = re.compile(r"\b(SecurePostHook|ZO_PreHook|ZO_PostHook)\(\s*([A-Z][A-Z0-9_]*)\s*,\s*\"(\w+)\"")
REGISTER_CALL = re.compile(r"RegisterForEvent\(\s*([^,]+?)\s*,\s*(EVENT_[A-Z0-9_]+)")
FILTER_CALL = re.compile(r"AddFilterForEvent\(\s*([^,]+?)\s*,\s*(EVENT_[A-Z0-9_]+)")
CHAT_CALL = re.compile(r"(?:^|[^\w.:])d\(|CHAT_SYSTEM:AddMessage\(|CHAT_ROUTER:AddSystemMessage\(")
# What sends a message. StartChatInput is not here: it opens the chat box with a text, and the player sends it.
CHAT_SEND = re.compile(r"\b(?:AutoSendChatInput|AutoSendTextEntry|SubmitTextEntry|ZO_ChatSystem_SubmitChat|"
                       r"ZO_LinkHandler_InsertLinkAndSubmit|SendChatMessage|ExecuteChatCommand)\b")

# Account-wide saved variables, with the reason each one is shared across
# characters and servers on purpose (docs/ESOUI_RULES.md, "On purpose").
ACCOUNT_WIDE_SAVED_VARS = {
    "KelaPadUIEnhanced_SV": "one table for every character on the account; feature toggles and layout are "
                            "the same on NA, EU and PTS, so one copy is intended",
}

# Base-game methods this add-on replaces on purpose (kpui_features/kpui_info_tooltip.lua). A
# replacement does not follow the game when the game changes the method, so each one is recorded
# with a fingerprint (sha1 of the whitespace-normalised body, first 12 characters) of the base body
# it was last reconciled with. The `replaced` check warns when the game's body no longer matches:
# compare the new base method with the replacement, port what changed, then update the fingerprint.
# "why" is the reason a post-hook cannot do it; "gaps" is what the replacement knowingly does
# differently from the base method.
REPLACED_BASE_METHODS = {
    "AddTypeSlotUniqueLine": {
        "file": "publicallingames/tooltip/itemtooltips.lua", "sha": "30f557218746",
        "why": "the add-on puts item type, armor weight and style on one line; a post-hook cannot remove the lines "
               "the base method adds",
        "gaps": "the base shows the style only when the item says so (GetItemLinkShowItemStyleInTooltip)",
    },
    "AddItemValue": {
        "file": "publicallingames/tooltip/itemtooltips.lua", "sha": "deed7828cb5b",
        "why": "the value line moves into the add-on's trading line under the title (AddItemTitle); the base line "
               "would show it twice",
        "gaps": "the base value section (valueStatsSection) is not added at all",
    },
    "AddPoisonInfo": {
        "file": "publicallingames/tooltip/itemtooltips.lua", "sha": "9ddfe0a5f6ed",
        "why": "the add-on lays the poison count and name out as one line in its own style",
        "gaps": "the base poisonCountSection and equippedPoisonSection styles are not used",
    },
    "AddEnchant": {
        "file": "publicallingames/tooltip/itemtooltips.lua", "sha": "8a219b609403",
        "why": "the add-on shows the enchant as one line with an icon and the diff as its own section",
        "gaps": "the base itemBonusSuppressedSection and itemBonusSuppressedDescription styles for a suppressed "
                "enchant are not used (the suppression values are still returned to the caller)",
    },
}

# Files that use ZO_PreHook, with why a post-hook cannot do the job. A pre-hook that returns
# true replaces the game's method for that call, and the replacement does not follow the
# game when it changes. Each use here only filters data on its way in, or blocks a call that
# is itself a base-game bug, and the original runs in every other case.
PREHOOK_REASONS = {
    "kpui_features/filters/kpui_achievement_filters.lua": "filters the achievement ids and category rows the "
                                                          "achievements screen is assembling: AddAchievements has "
                                                          "its id list trimmed before it reads it, and AddEntry is "
                                                          "skipped for a category with no matching achievement (hooked "
                                                          "on the list's class, acting only for this screen's list); "
                                                          "the game's list, chains and selection still run",
    "kpui_features/filters/kpui_antiquityfilters_gamepad.lua": "trims the scroll data of the antiquity journal list "
                                                               "before CommitScrollList draws it; the hook returns "
                                                               "nothing, so the original always runs",
    "kpui_features/filters/kpui_recipe_filters.lua": "DoesRecipePassFilter (hooked on ZO_SharedProvisioner, acting only "
                                                     "for the gamepad screen) is a pure data predicate: returning "
                                                     "true rejects one recipe and otherwise the game's own predicate runs; "
                                                     "the AddEntry hook only puts a star before a favorite's name "
                                                     "and never skips the original",
    "kpui_features/fixes/kpui_group_menu_fix.lua": "UpdateMenuList is blocked while the group scene is not showing: "
                                                    "the game (and LibGroupSocket) calls it for a closed menu, which "
                                                    "leaves the group panel over the HUD (the full analysis is at the "
                                                    "top of the file); the original runs whenever the scene shows",
}

# Files that use pcall(), with why each call guards a failure the game can
# really raise. A pcall can hide a bug, so each file is listed here by review.
PCALL_REASONS = {
    "KelaPadUI.lua": "the legacy-conflict dialog is shown two seconds after the player is in game, because dialogs "
                     "are unreliable before the gamepad UI exists (KelaWarnLegacyAddon); the pcall keeps a failed "
                     "dialog from raising an error, and the failure is written to the debug log",
    "kpui_core/kpui_diag.lua": "opt-in debug dump (its manifest line is commented out); each section runs on its own "
                               "so one failing game call does not stop the rest of the report",
    "kpui_core/kpui_gamepad_browser.lua": "runs one data source call with the refresh guard set (the source can read "
                                          "another add-on's data); the guard is cleared and the failure logged, not raised",
    "kpui_core/kpui_gamepad_sheet.lua": "runs a sheet page's Actions and Build functions: the pages are written per "
                                        "data source (Fight Stats, the journals), and a failing page must not close "
                                        "the screen or repeat an error on every redraw; both failures are logged",
    "kpui_features/journals/fightstats/kpui_fight_tally.lua": "BuildDetail assembles a whole saved fight from many "
                                                             "counters and the group data of other players; a failure "
                                                             "drops that one record and is logged, not raised",
    "kpui_features/journals/kpui_loot_log.lua": "runs inside Loot Log's own refresh loop, which must not receive an "
                                                "error raised from this add-on",
    "kpui_features/journals/kpui_raidificator.lua": "reads Raidificator's achievement data, another add-on's function",
    "kpui_features/tradinghouse/kpui_tradinghouse_data.lua": "calls MasterMerchant's tooltip stats, another add-on's "
                                                             "function that runs for every item tooltip; a failure "
                                                             "inside it must not break the tooltip",
}

# Textures that stay DXT1 on purpose, with the evidence (kpui_textures/).
DDS_DXT1_ALLOWED = {
    "kpui_textures/traded.dds": "a 64x64 icon whose background is transparent: most of its 4x4 blocks use the "
                                "1-bit transparent index. DXT5 would need every colour block re-encoded, a lossy "
                                "change, so it stays until the artist decides otherwise",
}

# Names the add-on uses that are in neither the base game's source nor the API
# documentation, with the reason the code is still safe.
UNVERIFIED_GLOBAL_REASONS = {
    "FancyActionBar": "the global of the optional add-on Fancy Action Bar+, tested so this add-on's own inactive "
        "bar stays off beside it (kpui_action_bar.lua). It is not installed here: confirm with /script "
        "d(FancyActionBar) where it is, and fix the name if that prints nil",
    "ActionDurationReminder": "the global of the optional add-on Action Duration Reminder, tested for the same reason "
        "and not installed here either: confirm with /script d(ActionDurationReminder) where it is",
    "ZO_BATTLEGROUND_SCOREBOARD_PLAYER_SMALL_ROW_HEIGHT_GAMEPAD": "a probe for an official fix that defines it "
        "(kpui_basegame_fixes.lua): an undefined global reads as nil, so the probe is safe when the name is absent",
}

# Start tags in XML: element name and attributes (comments are blanked first).
XML_TAG = re.compile(r"<([A-Za-z_][\w.-]*)((?:\s+[A-Za-z_][\w:.-]*\s*=\s*(?:\"[^\"]*\"|'[^']*'))*)\s*/?>")
XML_ATTR = re.compile(r"([A-Za-z_][\w:.-]*)\s*=\s*(?:\"[^\"]*\"|'[^']*')")
XML_COMMENT = re.compile(r"<!--.*?-->", re.S)
# An element is compared only once the base game uses it this many times.
XML_MIN_BASE_TAGS = 20
# A call written in an XML body, such as <OnInitialized>Name(self)</OnInitialized>.
XML_HANDLER_CALL = re.compile(r"(?<![\w.:])((?:[A-Za-z_]\w*\.)*[A-Za-z_]\w*)\(\s*self\b")
# Global names only (no "local"): an XML body can call a global and nothing else.
# Column 0 only: an indented definition sits inside a block or function body, so it
# exists only once that body has run, which is too late for an XML handler.
GLOBAL_FUNCTION = re.compile(r"^function\s+([A-Za-z_][\w.:]*)\s*\(")
GLOBAL_ASSIGNED = re.compile(r"^([A-Za-z_][\w.]*)\s*=(?!=)")

STRING_LITERAL = re.compile(r"\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'")
BLOCK_OPEN = re.compile(r"\b(?:function|if|do|repeat)\b")
BLOCK_CLOSE = re.compile(r"\b(?:end|until)\b")
SLASH_COMMAND = re.compile(r"\bSLASH_COMMANDS\s*\[")

# Events the engine can filter but that a call without AddFilterForEvent
# still delivers for every change (interface settings: one event per setting).
FILTERABLE_EVENTS = {"EVENT_INTERFACE_SETTING_CHANGED"}
REGISTER_HANDLER = re.compile(r"RegisterForEvent\(\s*([^,]+?)\s*,\s*(EVENT_[A-Z0-9_]+)\s*,\s*([A-Za-z_][\w.]*)\s*\)")
BAG_FILTER = re.compile(r"AddFilterForEvent\(\s*([^,]+?)\s*,\s*EVENT_INVENTORY_SINGLE_SLOT_UPDATE\s*,\s*REGISTER_FILTER_BAG_ID\b")
FUNCTION_DEF = re.compile(r"^(\s*)(?:local\s+)?function\s+([A-Za-z_][\w.:]*)\s*\(([^)]*)\)")
ACCOUNT_WIDE_SAVED = re.compile(r"ZO_SavedVars:NewAccountWide\(\s*[\"']([^\"']+)[\"']")
PCALL_CALL = re.compile(r"\bpcall\(")
PREHOOK_CALL = re.compile(r"\bZO_PreHook\(")
# A name tested for existence: "if NAME then", "and NAME and", "and NAME ~= nil".
# A name used as a value, as in "x and NAME or y", is not a test and is not matched.
GUARD_NAME = re.compile(r"\b(?:if|and)\s+([A-Za-z_]\w*)(?=\s*(?:then\b|and\b|~=|==|$))")
# Other ways to write "does this exist": NAME and NAME(...), type(NAME) == "function", not NAME.
GUARD_FORMS = (
    GUARD_NAME,
    re.compile(r"(?<![\w.:])([A-Z]\w*)\s+(?:and|or)\s+\1\s*\("),
    # code_of() empties the strings, so the type name itself is not there to match.
    re.compile(r"\btype\(\s*([A-Z]\w*)\s*\)\s*[=~]=\s*\""),
    re.compile(r"\bnot\s+([A-Z]\w*)(?!\w)(?=\s*(?:then\b|or\b|and\b|\)|$))"),
    re.compile(r"(?<![\w.:])([A-Z]\w*)\s*[=~]=\s*nil\b"),
)
GAME_PREFIX_NAME = re.compile(r"\b(?:ZO|SI)_[A-Za-z0-9_]+\b")
NAME_TOKEN = re.compile(r"[A-Za-z_]\w*")
FONT_XML = re.compile(r"\bfont\s*=\s*\"([^\"]+)\"")
FONT_LUA = re.compile(r"SetFont\(\s*[\"']([^\"']+)[\"']")
TOP_LEVEL_DEFINITION = re.compile(r"^(?:function[ \t]+([A-Za-z_]\w*)[ \t]*\(|([A-Za-z_]\w*)[ \t]*=(?!=))", re.M)
ALIAS_LINE = re.compile(r"^local\s+KelaPadUI\s*=\s*KelaPadUI\s*(?:--.*)?$")
TABLE_CREATED = re.compile(r"^KelaPadUI\s*=", re.M)
KELA_TABLE_USE = re.compile(r"\bKelaPadUI\.")


@dataclass
class Finding:
    rule: str
    level: str  # "error" (an ESOUI rule) or "warn" (a best practice)
    where: str
    message: str

    def line(self) -> str:
        return f"{self.level.upper()} [{self.rule}] {self.where}: {self.message}"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def shipped_files(suffix: str) -> list[Path]:
    return sorted(
        p for p in ROOT.rglob(f"*{suffix}")
        if not (set(p.relative_to(ROOT).parts) & SKIP_PARTS)
    )


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def strip_comment(line: str) -> str:
    """The code part of one Lua line (a "--" outside a string starts a comment)."""
    in_string = None
    for index, char in enumerate(line):
        if in_string:
            if char == in_string and line[index - 1] != "\\":
                in_string = None
        elif char in "\"'":
            in_string = char
        elif line.startswith("--", index):
            return line[:index]
    return line


def comment_of(line: str) -> str:
    code = strip_comment(line)
    return line[len(code):] if len(code) < len(line) else ""


def manifest_fields() -> dict[str, str]:
    fields = {}
    for line in read(MANIFEST).splitlines():
        match = re.match(r"^##\s*([A-Za-z]+):\s*(.*?)\s*$", line)
        if match:
            fields[match.group(1)] = match.group(2)
    return fields


def installed_addon_version(name: str) -> int | None:
    folder = ADDONS / name
    for candidate in (folder / f"{name}.txt", folder / f"{name}.addon"):
        if candidate.exists():
            match = re.search(r"^##\s*AddOnVersion:\s*(\d+)", read(candidate), re.M)
            if match:
                return int(match.group(1))
    return None


# ---------------------------------------------------------------------------
# Rules
# ---------------------------------------------------------------------------

def check_manifest() -> list[Finding]:
    findings = []
    fields = manifest_fields()
    where = MANIFEST.name
    for item in fields.get("DependsOn", "").split():
        match = re.fullmatch(r"([\w.-]+)>=(\d+)", item)
        if not match:
            findings.append(Finding("manifest", "error", where,
                                    f"DependsOn '{item}' needs a minimum version, e.g. {item}>=<its AddOnVersion>"))
            continue
        name, minimum = match.group(1), int(match.group(2))
        installed = installed_addon_version(name)
        if installed is not None and installed < minimum:
            findings.append(Finding("manifest", "warn", where,
                                    f"DependsOn {name}>={minimum} but the installed copy is {installed}"))
    api = fields.get("APIVersion", "").split()
    if not api or len(api) > 2:
        findings.append(Finding("manifest", "error", where,
                                f"APIVersion must list one or two values (the game reads only two), found {len(api)}"))
    saved = fields.get("SavedVariables", "").split()
    if saved and not saved[0].startswith(ADDON_NAME):
        findings.append(Finding("manifest", "error", where,
                                f"the first saved variable '{saved[0]}' must be named after the add-on ({ADDON_NAME}_...)"))
    for name in saved[1:]:
        if not name.startswith(ADDON_NAME) and name not in LEGACY_SAVED_VARIABLES:
            findings.append(Finding("manifest", "error", where,
                                    f"saved variable '{name}' is not named after the add-on; add it to LEGACY_SAVED_VARIABLES with a reason if it must stay"))
    return findings


def squash(text: str) -> str:
    """Lower case with runs of whitespace as one space, so a name split over lines matches."""
    return re.sub(r"\s+", " ", text).lower()


def readme_section(title: str) -> str:
    sections = re.split(r"^## ", read(README), flags=re.M)
    return next((s for s in sections if s.lower().startswith(title.lower())), "")


def check_description() -> list[Finding]:
    findings = []
    text = read(README)
    where = README.name
    sections = re.split(r"^## ", text, flags=re.M)
    top = sections[0]
    if "AI disclosure" not in top:
        findings.append(Finding("description", "error", where,
                                "the AI disclosure must come first, before the first section"))
    requires = next((line for line in top.splitlines() if line.lstrip("*").lower().startswith("requires")), None)
    depends = [item.split(">=")[0] for item in manifest_fields().get("DependsOn", "").split()]
    if depends and not requires:
        findings.append(Finding("description", "error", where,
                                "a 'Requires:' line naming every DependsOn must come before the first section"))
    elif requires:
        for name in depends:
            if name.lower() not in requires.lower():
                findings.append(Finding("description", "error", where,
                                        f"the 'Requires:' line does not name {name}"))
    credits = next((s for s in sections if s.lower().startswith("credits")), None)
    if credits is None:
        findings.append(Finding("description", "error", where, "no '## Credits' section"))
        return findings
    for what, needle in CREDITED_SOURCES.items():
        if squash(needle) not in squash(credits):
            findings.append(Finding("description", "error", where,
                                    f"Credits do not name {needle} ({what})"))
    return findings


def check_chat() -> list[Finding]:
    findings = []
    for path in shipped_files(".lua"):
        name = rel(path)
        for number, line in enumerate(read(path).splitlines(), start=1):
            code = strip_comment(line)
            if CHAT_SEND.search(code):
                findings.append(Finding("chat", "error", f"{name}:{number}",
                                        "add-ons must not send chat for the player"))
            if CHAT_CALL.search(code) and name not in CHAT_OUTPUT_ALLOWED:
                findings.append(Finding("chat", "error", f"{name}:{number}",
                                        "chat output outside CHAT_OUTPUT_ALLOWED: use LibDebugLogger, "
                                        "or allow the file with the reason the player asked for it"))
    return findings


def check_libraries() -> list[Finding]:
    findings = []
    for path in shipped_files(".lua"):
        for number, line in enumerate(read(path).splitlines(), start=1):
            if "LibStub" in strip_comment(line):
                findings.append(Finding("libraries", "error", f"{rel(path)}:{number}",
                                        "LibStub is obsolete; use the library's global"))
    for manifest in list(ROOT.rglob("*.txt")) + list(ROOT.rglob("*.addon")):
        parts = set(manifest.relative_to(ROOT).parts)
        if manifest.parent == ROOT or parts & SKIP_PARTS:
            continue
        if re.search(r"^##\s*Title:", read(manifest), re.M):
            findings.append(Finding("libraries", "error", rel(manifest),
                                    "a bundled add-on or library: list it in DependsOn/OptionalDependsOn instead"))
    return findings


def check_event_filters() -> list[Finding]:
    findings = []
    for path in shipped_files(".lua"):
        lines = [strip_comment(line) for line in read(path).splitlines()]
        for index, code in enumerate(lines):
            match = REGISTER_CALL.search(code)
            if not match or match.group(2) not in HOT_EVENTS:
                continue
            namespace, event = match.group(1), match.group(2)
            window = lines[index + 1:index + 13]
            filters = [m for line in window for m in [FILTER_CALL.search(line)]
                       if m and m.group(1) == namespace and m.group(2) == event]
            where = f"{rel(path)}:{index + 1}"
            if not filters:
                findings.append(Finding("filters", "error", where,
                                        f"{event} registered without AddFilterForEvent; filter it in the engine"))
            elif len(filters) > 1:
                findings.append(Finding("filters", "error", where,
                                        f"{event} has {len(filters)} AddFilterForEvent calls for one namespace; "
                                        "a second call replaces the first, so put every filter in one call"))
    return findings


_source_cache: dict[str, str] | None = None


def base_game_sources() -> dict[str, str]:
    global _source_cache
    if _source_cache is None:
        _source_cache = {}
        if ESO_SOURCE.exists():
            for path in ESO_SOURCE.rglob("*.lua"):
                _source_cache[path.as_posix()] = read(path)
    return _source_cache


def class_of_object(name: str) -> tuple[str, bool] | None:
    """The class a base-game object is created from, and whether that class is global."""
    created = re.compile(rf"^\s*{name}\s*=\s*([A-Za-z_]\w*):New\(", re.M)
    for text in base_game_sources().values():
        match = created.search(text)
        if match:
            cls = match.group(1)
            is_local = re.search(rf"^\s*local\s+{cls}\s*=", text, re.M) is not None
            is_global = re.search(rf"^{cls}\s*=", text, re.M) is not None
            if not is_local and not is_global:
                # Defined in another file: global if any file assigns it at the top level.
                is_global = any(re.search(rf"^{cls}\s*=", t, re.M) for t in base_game_sources().values())
            return cls, is_global and not is_local
    return None


def check_object_hooks() -> list[Finding]:
    findings = []
    if not ESO_SOURCE.exists():
        return [Finding("hooks", "warn", "esoui-sourcecode", "base-game source not found; object hook check skipped")]
    for path in shipped_files(".lua"):
        for number, line in enumerate(read(path).splitlines(), start=1):
            match = HOOK_CALL.search(strip_comment(line))
            if not match or match.group(2) == "_G":
                continue
            found = class_of_object(match.group(2))
            if found and found[1]:
                findings.append(Finding("hooks", "error", f"{rel(path)}:{number}",
                                        f"{match.group(2)}.{match.group(3)} is hooked on the object; its class "
                                        f"{found[0]} is global, so hook {found[0]} (an object hook hides later "
                                        "class hooks by other add-ons)"))
    return findings


# ---------------------------------------------------------------------------
# Checks added after the moderator's review of 3.1.0 (ESOUI comment 203107).
# Each one reproduces a finding of that review, or a class of it.
# ---------------------------------------------------------------------------

NO_SOURCE = "base-game source not found"
NO_DEPENDENCIES = "required add-ons not installed"


def skipped(rule: str, what: str) -> Finding:
    return Finding(rule, "warn", "esoui-sourcecode", f"{NO_SOURCE}; {what} skipped")


def blank_comment(match: re.Match) -> str:
    """Replace an XML comment with spaces, keeping its line breaks (line numbers stay right)."""
    return re.sub(r"[^\n]", " ", match.group(0))


def code_of(line: str) -> str:
    """The code part of one Lua line with string contents emptied, so keywords in text do not count."""
    return STRING_LITERAL.sub('""', strip_comment(line))


_xml_cache: dict[str, str] | None = None
_top_cache: set[str] | None = None
_names_cache: set[str] | None = None
_xml_base: tuple[dict[str, int], dict[str, set[str]]] | None = None


def base_game_xml() -> dict[str, str]:
    global _xml_cache
    if _xml_cache is None:
        _xml_cache = {}
        if ESO_SOURCE.exists():
            for path in ESO_SOURCE.rglob("*.xml"):
                _xml_cache[path.as_posix()] = read(path)
    return _xml_cache


def base_top_level_names() -> set[str]:
    """Names the base game UI defines at column 0 of its Lua. They exist before any add-on loads."""
    global _top_cache
    if _top_cache is None:
        _top_cache = set()
        for text in base_game_sources().values():
            for match in TOP_LEVEL_DEFINITION.finditer(text):
                _top_cache.add(match.group(1) or match.group(2))
    return _top_cache


def base_game_names() -> set[str]:
    """Every identifier in the base game's Lua and XML, and in ESOUIDocumentation.txt."""
    global _names_cache
    if _names_cache is None:
        texts = list(base_game_sources().values()) + list(base_game_xml().values())
        docs = ESO_SOURCE.parent / "ESOUIDocumentation.txt"
        if docs.exists():
            texts.append(read(docs))
        _names_cache = set()
        for text in texts:
            _names_cache.update(match.group(0) for match in NAME_TOKEN.finditer(text))
    return _names_cache


def base_xml_elements() -> tuple[dict[str, int], dict[str, set[str]]]:
    """Tag count and attribute names for each element name, across the base game's XML."""
    global _xml_base
    if _xml_base is None:
        counts: dict[str, int] = {}
        attrs: dict[str, set[str]] = {}
        for text in base_game_xml().values():
            for match in XML_TAG.finditer(XML_COMMENT.sub(blank_comment, text)):
                element = match.group(1)
                counts[element] = counts.get(element, 0) + 1
                attrs.setdefault(element, set()).update(XML_ATTR.findall(match.group(2)))
        _xml_base = (counts, attrs)
    return _xml_base


def check_xml_attributes() -> list[Finding]:
    """An attribute on an element that the base game never sets on it.

    The moderator's XSD run rejects `font` on Control and `horizontalAlignment` on
    Control. The XSD itself is not in the source copy, so the rule is derived: an
    element the base game uses at least XML_MIN_BASE_TAGS times, with an attribute
    that no base-game tag of that element has.
    """
    if not ESO_SOURCE.exists():
        return [skipped("xml", "XML attribute check")]
    counts, seen = base_xml_elements()
    findings = []
    for path in shipped_files(".xml"):
        clean = XML_COMMENT.sub(blank_comment, read(path))
        for match in XML_TAG.finditer(clean):
            element = match.group(1)
            if counts.get(element, 0) < XML_MIN_BASE_TAGS:
                continue
            line = clean.count("\n", 0, match.start()) + 1
            for attr in XML_ATTR.findall(match.group(2)):
                if attr not in seen.get(element, set()):
                    findings.append(Finding("xml", "error", f"{rel(path)}:{line}",
                                            f"attribute '{attr}' is never set on <{element}> in the base game "
                                            f"({counts[element]} such tags there), so the XML schema rejects it; "
                                            "move it to the child that takes it, or drop it"))
    return findings


def manifest_load_order() -> dict[str, int]:
    """Each file the manifest loads, by its position (commented-out lines are not loaded)."""
    order: dict[str, int] = {}
    for line in read(MANIFEST).splitlines():
        entry = line.strip()
        if not entry or entry.startswith((";", "#")):
            continue
        if entry.lower().endswith((".lua", ".xml")):
            order.setdefault(entry.replace("\\", "/"), len(order))
    return order


def check_xml_handlers() -> list[Finding]:
    """Every function an XML body calls must be defined, or the call is nil and does nothing.

    The game creates an XML control, and runs its OnInitialized body, when it reaches the
    XML file in the manifest, so the Lua file that defines a KelaPadUI handler must be
    listed before that XML file."""
    globals_here: set[str] = set()
    defined_in: dict[str, set[str]] = {}
    for path in shipped_files(".lua"):
        for line in read(path).splitlines():
            code = strip_comment(line)
            for pattern in (GLOBAL_FUNCTION, GLOBAL_ASSIGNED):
                match = pattern.match(code)
                if match:
                    globals_here.add(match.group(1))
                    defined_in.setdefault(match.group(1), set()).add(rel(path))
    load_order = manifest_load_order()
    base_top = base_top_level_names() if ESO_SOURCE.exists() else None
    findings = []
    unverified = []
    for path in shipped_files(".xml"):
        clean = XML_COMMENT.sub(blank_comment, read(path))
        for match in XML_HANDLER_CALL.finditer(clean):
            name = match.group(1)
            where = f"{rel(path)}:{clean.count(chr(10), 0, match.start()) + 1}"
            if name.startswith("KelaPadUI."):
                if name not in globals_here:
                    findings.append(Finding("handlers", "error", where,
                                            f"{name}(self) is called from XML but no shipped file defines it at "
                                            "the top level; the call would be nil and do nothing"))
                    continue
                xml_at = load_order.get(rel(path))
                lua_at = [load_order[f] for f in defined_in[name] if f in load_order]
                if xml_at is None:
                    findings.append(Finding("handlers", "error", where, f"{rel(path)} is not in the manifest"))
                elif not lua_at:
                    findings.append(Finding("handlers", "error", where,
                                            f"{name} is defined only in file(s) the manifest does not load: "
                                            + ", ".join(sorted(defined_in[name]))))
                elif min(lua_at) > xml_at:
                    findings.append(Finding("handlers", "error", where,
                                            f"{name}(self) runs when {rel(path)} loads, but the manifest lists "
                                            f"the file that defines it ({', '.join(sorted(defined_in[name]))}) "
                                            "after it; move the Lua file above the XML file"))
                continue
            first = name.split(".")[0]
            if first in globals_here or (base_top is not None and first in base_top):
                continue
            if base_top is None:
                unverified.append(where)
            else:
                findings.append(Finding("handlers", "error", where,
                                        f"{name}(self) is called from XML but neither the add-on nor the base "
                                        "game defines it"))
    if unverified:
        findings.append(skipped("handlers", f"{len(unverified)} bare XML handler name(s) check"))
    return findings


def check_slash_commands() -> list[Finding]:
    """SLASH_COMMANDS set at the top level runs when the file loads, not when the add-on does."""
    findings = []
    for path in shipped_files(".lua"):
        depth = 0
        for number, line in enumerate(read(path).splitlines(), start=1):
            code = code_of(line)
            if depth == 0 and SLASH_COMMAND.search(code):
                findings.append(Finding("slash", "warn", f"{rel(path)}:{number}",
                                        "SLASH_COMMANDS is set when the file loads; register it from a "
                                        "KelaPadUI function that KelaPadUI_OnLoaded calls"))
            depth += len(BLOCK_OPEN.findall(code)) - len(BLOCK_CLOSE.findall(code))
    return findings


def check_file_scope_events() -> list[Finding]:
    """Events registered when the file loads, before the add-on's own EVENT_ADD_ON_LOADED."""
    findings = []
    for path in shipped_files(".lua"):
        depth = 0
        for number, line in enumerate(read(path).splitlines(), start=1):
            code = code_of(line)
            if depth == 0 and ":RegisterForEvent(" in code and "EVENT_ADD_ON_LOADED" not in code:
                findings.append(Finding("load_events", "error", f"{rel(path)}:{number}",
                                        "an event is registered when the file loads; register it from a "
                                        "KelaPadUI function that KelaPadUI_OnLoaded calls"))
            depth += len(BLOCK_OPEN.findall(code)) - len(BLOCK_CLOSE.findall(code))
    return findings


DOC_RETURNS = re.compile(r"^\* (\w+)\([^\n]*\n\*\* _Returns:_ \*([^*\n]+)\*", re.M)
# A call with a literal or constant fallback. The argument list may hold one level of calls.
CALL_OR = re.compile(r"(?<![\w.:])(\w+)\((?:[^()]|\([^()]*\))*\)\s+or\s+(?!not\b|nil\b)")


def check_needless_or() -> list[Finding]:
    """`Call() or fallback` where the API documents a first result that is never nil or false."""
    docs = ESO_SOURCE.parent / "ESOUIDocumentation.txt"
    if not docs.exists():
        return [skipped("needless_or", "ESOUIDocumentation.txt")]
    always = {name for name, kind in DOC_RETURNS.findall(read(docs)) if "nilable" not in kind and "bool" not in kind}
    findings = []
    for path in shipped_files(".lua"):
        for number, line in enumerate(read(path).splitlines(), start=1):
            code = strip_comment(line)
            for match in CALL_OR.finditer(code):
                # In "test and Call() or other" the fallback belongs to the test.
                if match.group(1) in always and not re.search(r"\band\b", code[:match.start()]):
                    findings.append(Finding("needless_or", "error", f"{rel(path)}:{number}",
                                            f"{match.group(1)}() always returns a value; remove the 'or'"))
    return findings


SAVED_CREATED = re.compile(r"\bKelaPadUIEnhanced_SV\s*=\s*\{")


def check_saved_created() -> list[Finding]:
    """The saved-variable table made by hand: ZO_SavedVars makes it in InitializeSettings."""
    return [Finding("saved_created", "error", f"{rel(path)}:{number}",
                    "KelaPadUIEnhanced_SV already exists once InitializeSettings has run; do not create it")
            for path in shipped_files(".lua")
            for number, line in enumerate(read(path).splitlines(), start=1)
            if SAVED_CREATED.search(strip_comment(line))]


def check_unfiltered_events() -> list[Finding]:
    """Events in FILTERABLE_EVENTS registered without AddFilterForEvent in the same namespace."""
    findings = []
    for path in shipped_files(".lua"):
        lines = [strip_comment(line) for line in read(path).splitlines()]
        for index, code in enumerate(lines):
            match = REGISTER_CALL.search(code)
            if not match or match.group(2) not in FILTERABLE_EVENTS:
                continue
            namespace, event = match.group(1), match.group(2)
            filtered = False
            for line in lines[index + 1:index + 13]:
                found = FILTER_CALL.search(line)
                if found and found.group(1) == namespace and found.group(2) == event:
                    filtered = True
            if not filtered:
                findings.append(Finding("filtered_events", "warn", f"{rel(path)}:{index + 1}",
                                        f"{event} is registered without AddFilterForEvent, so its callback runs "
                                        "for every change; filter it by the setting it needs"))
    return findings


def function_body(lines: list[str], name: str) -> tuple[list[str], list[str]] | None:
    """(parameter names, body lines) of the named function in one file, or None."""
    for index, code in enumerate(lines):
        match = FUNCTION_DEF.match(code)
        if match and match.group(2) == name:
            params = [p.strip() for p in match.group(3).split(",") if p.strip()]
            body = []
            for later in lines[index + 1:]:
                if later.rstrip() == match.group(1) + "end":
                    break
                body.append(later)
            return params, body
    return None


def check_redundant_bag_checks() -> list[Finding]:
    """A callback whose every registration is bag-filtered for EVENT_INVENTORY_SINGLE_SLOT_UPDATE
    but that still compares the bag id itself. A handler that is also registered unfiltered is
    reported by check_shared_callbacks instead."""
    findings = []
    for path in shipped_files(".lua"):
        lines = [strip_comment(line) for line in read(path).splitlines()]
        handlers: dict[str, list[tuple[int, bool]]] = {}
        for index, code in enumerate(lines):
            match = REGISTER_HANDLER.search(code)
            if not match:
                continue
            namespace, event, handler = match.group(1), match.group(2), match.group(3)
            filtered = False
            if event == "EVENT_INVENTORY_SINGLE_SLOT_UPDATE":
                for line in lines[index + 1:index + 13]:
                    found = BAG_FILTER.search(line)
                    if found and found.group(1) == namespace:
                        filtered = True
            handlers.setdefault(handler, []).append((index, filtered and event == "EVENT_INVENTORY_SINGLE_SLOT_UPDATE"))
        for handler, regs in handlers.items():
            if not all(filtered for _, filtered in regs):
                continue
            found = function_body(lines, handler)
            if found is None or len(found[0]) < 2 or found[0][1] == "_":
                continue
            bag = found[0][1]
            compare = re.compile(rf"\b{re.escape(bag)}\s*(?:==|~=)")
            if any(compare.search(line) for line in found[1]):
                findings.append(Finding("filtered_events", "warn", f"{rel(path)}:{regs[0][0] + 1}",
                                        f"{handler} is registered only for EVENT_INVENTORY_SINGLE_SLOT_UPDATE, "
                                        f"each with REGISTER_FILTER_BAG_ID, yet its body still compares {bag}; "
                                        "the filter already limits it to that bag"))
    return findings


def check_filtered_events() -> list[Finding]:
    return check_unfiltered_events() + check_redundant_bag_checks() + check_shared_callbacks()


def check_saved_variables() -> list[Finding]:
    findings = []
    for path in shipped_files(".lua"):
        for number, line in enumerate(read(path).splitlines(), start=1):
            for match in ACCOUNT_WIDE_SAVED.finditer(strip_comment(line)):
                name = match.group(1)
                if name not in ACCOUNT_WIDE_SAVED_VARS:
                    findings.append(Finding("saved", "warn", f"{rel(path)}:{number}",
                                            f"ZO_SavedVars:NewAccountWide('{name}') shares its data across every "
                                            "character and server on the account; list it in ACCOUNT_WIDE_SAVED_VARS "
                                            "with the reason"))
    return findings


def dds_summary(path: Path) -> tuple[str, int, int, int, int] | None:
    """(FourCC, width, height, DXT1 blocks using the transparent index, DXT1 block count), or None."""
    data = path.read_bytes()
    if len(data) < 128 or data[:4] != b"DDS ":
        return None
    height, width = struct.unpack_from("<II", data, 12)
    fourcc = data[84:88].decode("ascii", "replace")
    transparent = blocks = 0
    if fourcc == "DXT1":
        blocks = ((width + 3) // 4) * ((height + 3) // 4)
        for block in range(blocks):
            offset = 128 + block * 8
            color0, color1 = struct.unpack_from("<HH", data, offset)
            indices = struct.unpack_from("<I", data, offset + 4)[0]
            # A DXT1 block with colour0 <= colour1 has a transparent index (3).
            if color0 <= color1 and any(((indices >> (2 * i)) & 3) == 3 for i in range(16)):
                transparent += 1
    return fourcc, width, height, transparent, blocks


def check_textures() -> list[Finding]:
    findings = []
    for path in shipped_files(".dds"):
        where = rel(path)
        info = dds_summary(path)
        if info is None:
            findings.append(Finding("dds", "warn", where, "not a DDS file"))
            continue
        fourcc, width, height, transparent, blocks = info
        if fourcc in ("DXT3", "DXT5"):
            continue
        if fourcc == "DXT1" and where in DDS_DXT1_ALLOWED:
            continue
        if fourcc == "DXT1":
            message = (f"DXT1 ({width}x{height}); {transparent} of {blocks} blocks use the 1-bit transparent index. "
                       "ESOUI asks for DXT5 or DXT3; list it in DDS_DXT1_ALLOWED with the evidence if it must stay")
        else:
            message = f"{fourcc} ({width}x{height}); ESOUI asks for DXT5 or DXT3"
        findings.append(Finding("dds", "warn", where, message))
    return findings


def check_prehooks() -> list[Finding]:
    """ZO_PreHook can skip a base-game method; each file that uses it must say why it is needed."""
    findings = []
    used = set()
    for path in shipped_files(".lua"):
        name = rel(path)
        hits = [n for n, line in enumerate(read(path).splitlines(), start=1) if PREHOOK_CALL.search(code_of(line))]
        if hits:
            used.add(name)
        if hits and name not in PREHOOK_REASONS:
            findings.append(Finding("prehooks", "error", f"{name}:{hits[0]}",
                                    f"{len(hits)} ZO_PreHook() call(s) with no reason on record. A pre-hook that returns "
                                    "true replaces the game's method and breaks when the game changes it: use "
                                    "SecurePostHook, or list the file in PREHOOK_REASONS with why that is not possible"))
    for name in PREHOOK_REASONS:
        if name not in used:
            findings.append(Finding("prehooks", "error", name,
                                    "PREHOOK_REASONS lists a file that no longer uses ZO_PreHook(); remove it"))
    return findings


def check_replaced_methods() -> list[Finding]:
    """A base-game method this add-on replaces has changed in the game: the replacement is out of date."""
    if not ESO_SOURCE.exists():
        return [skipped("replaced", "replaced base-game method check")]
    import hashlib
    findings = []
    texts: dict[str, str] = {}
    for name, info in REPLACED_BASE_METHODS.items():
        path = info["file"]
        if path not in texts:
            file = ESO_SOURCE / path
            texts[path] = read(file) if file.exists() else ""
        match = re.search(r"^function ZO_Tooltip:%s\(.*?\n(?=end\n)" % re.escape(name), texts[path], re.S | re.M)
        if not match:
            findings.append(Finding("replaced", "warn", f"{path}",
                                    f"ZO_Tooltip:{name} is gone from the base game; the replacement of it in "
                                    "kpui_info_tooltip.lua may no longer be needed"))
            continue
        digest = hashlib.sha1(re.sub(r"\s+", " ", match.group(0)).strip().encode("utf-8")).hexdigest()[:12]
        if digest != info["sha"]:
            findings.append(Finding("replaced", "warn", "kpui_features/kpui_info_tooltip.lua",
                                    f"ZO_Tooltip:{name} changed in the base game ({path}; fingerprint {digest}, "
                                    f"reconciled with {info['sha']}). Compare it with the replacement, port what "
                                    "changed, then update REPLACED_BASE_METHODS"))
    return findings


def check_pcall() -> list[Finding]:
    findings = []
    used = set()
    for path in shipped_files(".lua"):
        name = rel(path)
        hits = [n for n, line in enumerate(read(path).splitlines(), start=1) if PCALL_CALL.search(code_of(line))]
        if hits:
            used.add(name)
        if hits and name not in PCALL_REASONS:
            findings.append(Finding("pcall", "warn", f"{name}:{hits[0]}",
                                    f"{len(hits)} pcall() call(s) with no reason on record; list the file in "
                                    "PCALL_REASONS with why each call guards a real failure, or remove the pcall"))
    for name in PCALL_REASONS:
        if name not in used:
            findings.append(Finding("pcall", "warn", name, "PCALL_REASONS lists a file that no longer uses pcall(); remove it"))
    return findings


def check_base_guards() -> list[Finding]:
    """`if NAME` / `and NAME` where the base game defines NAME at load: the test is always true."""
    if not ESO_SOURCE.exists():
        return [skipped("base_guards", "base-game existence check")]
    base = base_top_level_names()
    findings = []
    for path in shipped_files(".lua"):
        for number, line in enumerate(read(path).splitlines(), start=1):
            for match in GUARD_NAME.finditer(code_of(line)):
                name = match.group(1)
                if name in base:
                    findings.append(Finding("base_guards", "warn", f"{rel(path)}:{number}",
                                            f"{name} is defined at the top level of the base game UI, before any "
                                            "add-on loads, so this test is always true; remove it and keep the rest"))
    return findings


def check_unknown_names() -> list[Finding]:
    """ZO_ and SI_ names in the add-on that the base game source and docs never mention."""
    if not ESO_SOURCE.exists():
        return [skipped("unknown_names", "ZO_ and SI_ name check")]
    known = base_game_names()
    findings = []
    for path in shipped_files(".lua"):
        for number, line in enumerate(read(path).splitlines(), start=1):
            for name in GAME_PREFIX_NAME.findall(code_of(line)):
                if name not in known and name not in UNVERIFIED_GLOBAL_REASONS:
                    findings.append(Finding("unknown_names", "warn", f"{rel(path)}:{number}",
                                            f"{name} is in neither the base game source nor ESOUIDocumentation.txt; "
                                            "check the name, or list it in UNVERIFIED_GLOBAL_REASONS with the reason"))
    return findings


# Names that exist before any add-on loads: the API documentation lists every global function and
# constant the engine defines.
DOC_NAME = re.compile(r"^\* ([A-Za-z_]\w*)(?:\(|\s*$)", re.M)
# A global the base game assigns inside a function (a manager, a scene, a fragment): it is nil until
# that function has run, so a test for it can be real.
BASE_DEFERRED_ASSIGN = re.compile(r"^[ \t]+(?:_G\.)?([A-Za-z_]\w*)[ \t]*=(?!=)", re.M)
_api_cache: set[str] | None = None
_deferred_cache: set[str] | None = None
_known_elsewhere_cache: set[str] | None = None


def api_names() -> set[str]:
    """Global functions and constants listed in ESOUIDocumentation.txt."""
    global _api_cache
    if _api_cache is None:
        docs = ESO_SOURCE.parent / "ESOUIDocumentation.txt"
        _api_cache = set(DOC_NAME.findall(read(docs))) if docs.exists() else set()
    return _api_cache


# An assignment in the first level of a function body, so not inside an "if".
METHOD_ASSIGN = re.compile(r"^(?:    |\t)([A-Z][A-Z0-9_]*)[ \t]*=(?!=)", re.M)
METHOD_START = re.compile(r"^(?:local[ \t]+)?function[ \t]+([\w.:]+)", re.M)
FILE_SCOPE_NEW = re.compile(r"^(?:[A-Za-z_]\w*[ \t]*=[ \t]*)?([A-Za-z_]\w*):New\(", re.M)
# UI states add-ons do not run in.
OTHER_UI_STATES = ("/pregame/", "/internalingame/")
_file_scope_cache: set[str] | None = None
# Screens and scenes the base game creates from XML or from another object. Checked in game on
# 12/26/26 (API 101051): each exists when the add-on's files load. Check a new name there first.
CONFIRMED_AT_LOAD = {
    "ACTION_BAR_FRAGMENT", "ANTIQUITY_JOURNAL_GAMEPAD", "ANTIQUITY_JOURNAL_LIST_GAMEPAD", "GAMEPAD_ALCHEMY",
    "GAMEPAD_ALCHEMY_CREATION_SCENE", "GAMEPAD_AVA_BROWSER", "GAMEPAD_CHAT_SYSTEM", "GAMEPAD_COLLECTIONS_BOOK",
    "GAMEPAD_ENCHANTING", "GAMEPAD_ENCHANTING_CREATION_SCENE", "GAMEPAD_GROUP_MENU", "GAMEPAD_GROUP_ROLES_BAR",
    "GAMEPAD_GROUP_ROLES_FRAGMENT", "GAMEPAD_GROUP_SCENE", "GAMEPAD_PROVISIONER_CREATION_SCENE",
    "GAMEPAD_TOOLTIPS", "GAMEPAD_WORLD_MAP_SCENE", "GROUP_FINDER_GAMEPAD", "GROUP_LIST_GAMEPAD",
    "MAIN_MENU_GAMEPAD", "MAIN_MENU_GAMEPAD_SCENE", "PLAYER_ATTRIBUTE_BARS", "PLAYER_ATTRIBUTE_BARS_FRAGMENT",
    "PLAYER_SUBMENU_SCENE", "PROMOTIONAL_EVENTS_GAMEPAD", "PROMOTIONAL_EVENTS_LIST_GAMEPAD",
    "QUEST_JOURNAL_GAMEPAD", "VETERANCY_SCENE_GAMEPAD", "ZO_ACTIVITY_FINDER_ROOT_GAMEPAD",
}


def base_file_scope_objects() -> set[str]:
    """Globals a constructor assigns, when the base game calls that constructor at file scope.

    COMPANION_SKILLS_DATA_MANAGER is set in Initialize, but the file ends with
    ZO_CompanionSkillsDataManager:New(), so it exists before any add-on loads."""
    global _file_scope_cache
    if _file_scope_cache is None:
        _file_scope_cache = set()
        texts = [text for path, text in base_game_sources().items()
                 if not any(state in path for state in OTHER_UI_STATES)]
        created = {name for text in texts for name in FILE_SCOPE_NEW.findall(text)}
        for text in texts:
            starts = [(m.start(), m.group(1)) for m in METHOD_START.finditer(text)]
            for match in METHOD_ASSIGN.finditer(text):
                owner = next((name for at, name in reversed(starts) if at < match.start()), "")
                cls, _, method = owner.partition(":")
                if cls in created and method in ("New", "Initialize"):
                    _file_scope_cache.add(match.group(1))
    return _file_scope_cache


def base_deferred_names() -> set[str]:
    """Names the base game assigns inside a function, or names a control in its XML."""
    global _deferred_cache
    if _deferred_cache is None:
        _deferred_cache = set()
        for text in base_game_sources().values():
            _deferred_cache.update(BASE_DEFERRED_ASSIGN.findall(text))
        for text in base_game_xml().values():
            _deferred_cache.update(re.findall(r'\bname="([A-Za-z_]\w*)"', text))
    return _deferred_cache


def known_elsewhere() -> set[str]:
    """Every name this add-on defines, and every name in the add-ons it depends on."""
    global _known_elsewhere_cache
    if _known_elsewhere_cache is None:
        _known_elsewhere_cache = set()
        for path in shipped_files(".lua"):
            _known_elsewhere_cache.update(re.findall(r"^\s*(?:local\s+)?(?:function\s+)?([A-Za-z_]\w*)\s*[=(]", read(path), re.M))
        for path in shipped_files(".xml"):
            _known_elsewhere_cache.update(re.findall(r'\bname="([A-Za-z_]\w*)"', read(path)))
        fields = manifest_fields()
        wanted = set()
        for key in ("DependsOn", "OptionalDependsOn"):
            for entry in fields.get(key, "").split():
                wanted.add(re.split(r"[<>=]", entry)[0])
        for folder in ADDONS.iterdir():
            if folder.name in wanted and folder.is_dir():
                for path in list(folder.rglob("*.lua")) + list(folder.rglob("*.xml")):
                    _known_elsewhere_cache.update(NAME_TOKEN.findall(read(path)))
    return _known_elsewhere_cache


def dependencies_installed() -> bool:
    """Whether the required add-ons are in the folders next to this one (they are not on GitHub)."""
    required = [re.split(r"[<>=]", entry)[0] for entry in manifest_fields().get("DependsOn", "").split()]
    return all((ADDONS / name).is_dir() for name in required)


def check_guard_names() -> list[Finding]:
    """An existence test on a name that either always exists or exists nowhere.

    Baertram: do not make the AI assume; check in game (/script d(NAME), with the scene opened first
    when the game creates the object late) and test only what can really be missing. The tests that
    stay are the ones on objects not confirmed to exist at load, on installed optional
    add-ons, and on probes listed in UNVERIFIED_GLOBAL_REASONS."""
    if not ESO_SOURCE.exists():
        return [skipped("guards", "existence-test names check")]
    top = base_top_level_names()
    api = api_names()
    deferred = base_deferred_names()
    elsewhere = known_elsewhere()
    file_scope = base_file_scope_objects()
    # Without the add-ons' own files, a name from one of them cannot be told from a mistake.
    can_judge_unknown = dependencies_installed()
    findings = []
    if not can_judge_unknown:
        findings.append(Finding("guards", "warn", "AddOns", f"{NO_DEPENDENCIES}; test for undefined names skipped"))
    for path in shipped_files(".lua"):
        text = read(path)
        # Capitalised locals and parameters are not globals.
        own = set(re.findall(r"\blocal\s+(?:function\s+)?([A-Za-z_]\w*)", text))
        for params in re.findall(r"\bfunction\s*[\w.:]*\s*\(([^)]*)\)", text):
            own.update(p.strip() for p in params.split(","))
        for number, line in enumerate(text.splitlines(), start=1):
            tests = [m for form in GUARD_FORMS for m in form.finditer(code_of(line))]
            for match in tests:
                name = match.group(1)
                if not name[0].isupper() or name in own or name in UNVERIFIED_GLOBAL_REASONS:
                    continue
                where = f"{rel(path)}:{number}"
                if name in top:
                    # check_base_guards reports the plain forms; the other forms are reported here
                    if match.re is GUARD_NAME:
                        continue
                    findings.append(Finding("guards", "error", where,
                                            f"{name} is defined at the top level of the base game UI, before any "
                                            "add-on loads: the test is always true; remove it"))
                    continue
                if name in file_scope:
                    findings.append(Finding("guards", "error", where,
                                            f"{name} is created by a constructor the base game calls at file scope, "
                                            "before any add-on loads: the test is always true; remove it"))
                    continue
                if name in CONFIRMED_AT_LOAD:
                    findings.append(Finding("guards", "error", where,
                                            f"{name} was confirmed in game to exist when the add-on loads: "
                                            "the test is always true; remove it"))
                    continue
                if name in api:
                    findings.append(Finding("guards", "error", where,
                                            f"{name} is a documented API name, defined before any add-on loads: "
                                            "the test is always true; remove it"))
                elif can_judge_unknown and name not in deferred and name not in elsewhere:
                    findings.append(Finding("guards", "error", where,
                                            f"{name} is not defined by the base game as a global, by this add-on, "
                                            "or by a dependency, so the test is always false; check it in game "
                                            "with /script d(" + name + ") and remove the code or fix the name"))
    return findings


def check_shared_callbacks() -> list[Finding]:
    """One callback registered both with and without a filter (Baertram: split it).

    A callback that serves a filtered event and an unfiltered one must test, in its body, what the
    filter does for the first. Give each event its own callback and call the shared part from both."""
    findings = []
    for path in shipped_files(".lua"):
        lines = [strip_comment(line) for line in read(path).splitlines()]
        handlers: dict[str, list[tuple[int, str, bool]]] = {}
        for index, code in enumerate(lines):
            match = REGISTER_HANDLER.search(code)
            if not match:
                continue
            namespace, event, handler = match.group(1), match.group(2), match.group(3)
            filtered = any(
                (found := FILTER_CALL.search(line)) and found.group(1) == namespace and found.group(2) == event
                for line in lines[index + 1:index + 13])
            handlers.setdefault(handler, []).append((index, event, filtered))
        for handler, regs in handlers.items():
            if len({filtered for _, _, filtered in regs}) > 1:
                events = ", ".join(sorted({event for _, event, _ in regs}))
                findings.append(Finding("filtered_events", "error", f"{rel(path)}:{regs[0][0] + 1}",
                                        f"{handler} is registered for {events} with and without a filter; "
                                        "give each event its own callback and call the shared part from both"))
    return findings



def check_font_names() -> list[Finding]:
    """A font named in XML or Lua that the base game does not define falls back to a small default."""
    if not ESO_SOURCE.exists():
        return [skipped("fonts", "font name check")]
    known = base_game_names()
    findings = []

    def check(where: str, font: str) -> None:
        name = font.split("|")[0]
        if name and "$" not in name and " " not in name and name not in known:
            findings.append(Finding("fonts", "warn", where,
                                    f"font '{name}' is not in the base game; the text falls back to a small default"))

    for path in shipped_files(".xml"):
        clean = XML_COMMENT.sub(blank_comment, read(path))
        for match in FONT_XML.finditer(clean):
            check(f"{rel(path)}:{clean.count(chr(10), 0, match.start()) + 1}", match.group(1))
    for path in shipped_files(".lua"):
        for number, line in enumerate(read(path).splitlines(), start=1):
            for match in FONT_LUA.finditer(strip_comment(line)):
                check(f"{rel(path)}:{number}", match.group(1))
    return findings


def check_local_alias() -> list[Finding]:
    """A file that reads KelaPadUI. needs `local KelaPadUI = KelaPadUI` above its first use."""
    findings = []
    for path in shipped_files(".lua"):
        name = rel(path)
        if name.startswith("kpui_lang/"):
            continue
        lines = read(path).splitlines()
        uses = [n for n, line in enumerate(lines, start=1) if KELA_TABLE_USE.search(code_of(line))]
        if not uses or TABLE_CREATED.search("\n".join(lines)):
            continue
        alias = next((n for n, line in enumerate(lines, start=1) if ALIAS_LINE.match(line.rstrip())), None)
        if alias is None or alias > uses[0]:
            findings.append(Finding("local_alias", "warn", f"{name}:{uses[0]}",
                                    f"KelaPadUI is used {len(uses)} time(s) with no 'local KelaPadUI = KelaPadUI' "
                                    "above the first use; add it after the header comment"))
    return findings


# ---------------------------------------------------------------------------
# Best practices
# ---------------------------------------------------------------------------

def sibling_addons() -> list[set[str]]:
    """Each installed add-on as the set of names a comment may use for it:
    its folder name and its manifest title (colour codes removed)."""
    addons = []
    for folder in ADDONS.iterdir():
        if not folder.is_dir() or folder.name in (ADDON_NAME, "KelaPadUI"):
            continue
        names = {folder.name}
        for candidate in (folder / f"{folder.name}.txt", folder / f"{folder.name}.addon"):
            if candidate.exists():
                match = re.search(r"^##\s*Title:\s*(.+)$", read(candidate), re.M)
                if match:
                    title = re.sub(r"\|c[0-9A-Fa-f]{6}|\|r", "", match.group(1)).strip()
                    if title:
                        names.add(title)
        names = {name for name in names if len(name) > 5}
        if names:
            addons.append(names)
    return addons


def check_credits_hints() -> list[Finding]:
    findings = []
    # Credited, or listed under Requirements as an integration (an add-on or
    # library used through its own API, which the Credits cover as a group).
    known = squash(readme_section("credits") + " " + readme_section("requirements"))
    addons = [names for names in sibling_addons() if not names & set(NAMED_NOT_SOURCES)]
    seen = set()
    for path in shipped_files(".lua"):
        for number, line in enumerate(read(path).splitlines(), start=1):
            comment = comment_of(line)
            if not comment or not SOURCE_PHRASES.search(comment):
                continue
            for names in addons:
                name = next((n for n in names if n in comment), None)
                if name and not any(squash(n) in known for n in names) and name not in seen:
                    seen.add(name)
                    findings.append(Finding("credits", "warn", f"{rel(path)}:{number}",
                                            f"a comment names {name} as a source but the Credits do not; "
                                            "credit it or reword the comment if it is only an integration"))
    return findings


def check_keybinds() -> list[Finding]:
    count = sum(len(re.findall(r"<Action\b", read(p))) for p in ROOT.rglob("bindings.xml"))
    if count > MAX_KEYBINDS:
        return [Finding("keybinds", "warn", "bindings.xml",
                        f"{count} keybinds; the game allows 100 in total across every add-on")]
    return []


RULE_CHECKS = [
    ("manifest", "Manifest: versioned dependencies, API version, saved-variable names", check_manifest),
    ("description", "Description: AI disclosure, dependencies at the top, credits", check_description),
    ("chat", "No chat output except on request; never sends chat", check_chat),
    ("libraries", "No LibStub, no bundled libraries", check_libraries),
    ("filters", "Event filters on high-frequency events", check_event_filters),
    ("hooks", "Hook classes, not objects, where the class is global", check_object_hooks),
    ("credits", "Credits for every source a comment names", check_credits_hints),
    ("keybinds", "Few keybinds", check_keybinds),
    ("xml", "XML: attributes the base game never sets on an element (XSD)", check_xml_attributes),
    ("handlers", "XML handlers: every function an XML body calls is defined", check_xml_handlers),
    ("prehooks", "ZO_PreHook: each file that uses one says why a post-hook cannot", check_prehooks),
    ("slash", "Slash commands registered from a function, not at file load", check_slash_commands),
    ("load_events", "Events registered from a function, not at file load", check_file_scope_events),
    ("needless_or", "No fallback after an API call that always returns a value", check_needless_or),
    ("saved_created", "Saved variables are not created by hand", check_saved_created),
    ("filtered_events", "Event filters: interface settings and bag-filtered callbacks", check_filtered_events),
    ("saved", "Saved variables: account-wide ones are listed with a reason", check_saved_variables),
    ("dds", "Textures: DDS compression DXT5 or DXT3, or a listed exception", check_textures),
    ("pcall", "Defensive pcall(): each file that uses one says why", check_pcall),
    ("replaced", "Replaced base-game tooltip methods still match the game", check_replaced_methods),
    ("base_guards", "Existence checks on base-game globals that always exist", check_base_guards),
    ("unknown_names", "ZO_ and SI_ names the base game does not define", check_unknown_names),
    ("guards", "Existence tests: only on what can really be missing", check_guard_names),
    ("fonts", "Font names the base game does not define", check_font_names),
    ("local_alias", "Local alias for the one global table", check_local_alias),
]


def run_checks() -> list[Finding]:
    findings = []
    for _, _, check in RULE_CHECKS:
        findings.extend(check())
    return findings


def audit_result() -> tuple[list[str], list[str]]:
    """Hard rule failures as audit error lines, and the checks that could not run.

    A check that needs the base-game source or the required add-ons is skipped, with a warning,
    when they are missing. The audit must say so: "clean" is not the same as "not checked"."""
    findings = run_checks()
    errors = ["ESOUI " + f.line() for f in findings if f.level == "error"]
    skipped = sorted({f"{f.rule} ({reason})" for f in findings for reason in (NO_SOURCE, NO_DEPENDENCIES)
                      if f.level == "warn" and reason in f.message})
    return errors, skipped


def audit_errors() -> list[str]:
    """Hard rule failures as audit error lines (used by _tools/audit_addon.py)."""
    return audit_result()[0]


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------

def globals_by_file() -> dict[str, list[tuple[str, str]]] | None:
    """{file: [(global name, class)]} from lua_names --report, or None without Node.js."""
    if not shutil.which("node"):
        return None
    try:
        result = subprocess.run([sys.executable, str(ROOT / "_tools" / "lua_names.py"), "--report", "--json"],
                                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
        data = json.loads(result.stdout)
    except (subprocess.SubprocessError, json.JSONDecodeError):
        return None
    by_file: dict[str, list[tuple[str, str]]] = {}
    for name, info in data.items():
        for path in info.get("defined", []):
            by_file.setdefault(path, []).append((name, info.get("class", "")))
    return by_file


def report(findings: list[Finding]) -> str:
    out = [f"# ESOUI rules report: {ADDON_NAME} {manifest_fields().get('Version', '')}", "",
           f"Checked against <{RULES_URL}> by `_tools/esoui_rules.py`. Decisions",
           "are in `docs/ESOUI_RULES.md`.", "",
           "| Check | Errors | Warnings |", "| --- | --- | --- |"]
    for key, title, _ in RULE_CHECKS:
        errors = sum(1 for f in findings if f.rule == key and f.level == "error")
        warns = sum(1 for f in findings if f.rule == key and f.level == "warn")
        out.append(f"| {title} | {errors} | {warns} |")
    out += ["", "## Findings", ""]
    if not findings:
        out.append("None.")
    for f in findings:
        out.append(f"- **{f.level}** `{f.where}`: {f.message}")
    out += ["", "## Globals each file creates", "",
            "From `_tools/lua_names.py --report`. Everything should be a field of `KelaPadUI`;",
            "the names below are the deliberate exceptions (`kept`: saved variables and the",
            "documented game-name copy).", ""]
    by_file = globals_by_file()
    if by_file is None:
        out.append("Not available: Node.js is needed for `lua_names.py`.")
    elif not by_file:
        out.append("None.")
    else:
        for path in sorted(by_file):
            names = ", ".join(f"`{name}` ({cls})" for name, cls in sorted(by_file[path]))
            out.append(f"- `{path}`: {names}")
    out += ["", "## Allowed exceptions", ""]
    for name, why in NAMED_NOT_SOURCES.items():
        out.append(f"- `{name}` named in a comment, not a source: {why}.")
    for name, why in LEGACY_SAVED_VARIABLES.items():
        out.append(f"- Saved variable `{name}`: {why}.")
    for name, why in CHAT_OUTPUT_ALLOWED.items():
        out.append(f"- Chat output in `{name}`: {why}.")
    for name, why in ACCOUNT_WIDE_SAVED_VARS.items():
        out.append(f"- Account-wide saved variable `{name}`: {why}.")
    for name, info in REPLACED_BASE_METHODS.items():
        out.append(f"- Replaced base method `ZO_Tooltip:{name}`: {info['why']}. Differs from the base: {info['gaps']}.")
    for name, why in PREHOOK_REASONS.items():
        out.append(f"- ZO_PreHook() in `{name}`: {why}.")
    for name, why in PCALL_REASONS.items():
        out.append(f"- pcall() in `{name}`: {why}.")
    for name, why in DDS_DXT1_ALLOWED.items():
        out.append(f"- DXT1 texture `{name}`: {why}.")
    for name, why in UNVERIFIED_GLOBAL_REASONS.items():
        out.append(f"- Name `{name}` not in the base game sources or docs: {why}.")
    return "\n".join(out) + "\n"


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--report", action="store_true", help="write a Markdown report")
    parser.add_argument("--out", type=Path, help="where --report writes (default stdout)")
    args = parser.parse_args()
    findings = run_checks()
    if args.report:
        text = report(findings)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(text, encoding="utf-8")
            print(f"Wrote {args.out}")
        else:
            print(text)
    else:
        for f in findings:
            print(f.line())
    errors = sum(1 for f in findings if f.level == "error")
    print(f"ESOUI RULES {'FAILED' if errors else 'PASSED'}: {errors} error(s), "
          f"{len(findings) - errors} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
