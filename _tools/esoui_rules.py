#!/usr/bin/env python3
"""Check KelaPadUI Enhanced against ESOUI's add-on rules and best practices.

ESOUI asks every add-on to follow "Please read: Before you release a new/update
your addons (rules & best practice)" (https://www.esoui.com/forums/showthread.php?t=10790).
A moderator reviewed this add-on against it and reported leaking globals and
other problems; docs/ESOUI_RULES.md records that review and every decision.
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

Best practices (warnings; reported, never fatal):
  credits       a code comment that names another add-on as a source while
                README.md's Credits do not mention it
  keybinds      more than a few keybinds (the game allows 100 in total)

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
    "kpui_features/kpui_dungeon_finder.lua": "answers /pledges",
    "kpui_features/companion/kpui_companion.lua": "rapport lines, behind the Rapport changes in chat setting (7424)",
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
CHAT_SEND = re.compile(r"\b(?:StartChatInput|SendChatMessage|ExecuteChatCommand)\b")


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
]


def run_checks() -> list[Finding]:
    findings = []
    for _, _, check in RULE_CHECKS:
        findings.extend(check())
    return findings


def audit_errors() -> list[str]:
    """Hard rule failures as audit error lines (used by _tools/audit_addon.py)."""
    return ["ESOUI " + f.line() for f in run_checks() if f.level == "error"]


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
           f"Checked against <{RULES_URL}> by `_tools/esoui_rules.py`. Decisions and the full",
           "review are in `docs/ESOUI_RULES.md`.", "",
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
            "the names below are the deliberate exceptions (`kept`: saved variables, XML handlers,",
            "documented game-name copies).", ""]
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
