#!/usr/bin/env python3
"""Check KelaPadUI Enhanced against base-game and add-on updates.

Three checks, each comparing against the accepted baseline in
.claude/factory/compat-baseline.json:

  game      Fetches the base-game UI source (esoui-sourcecode, read-only; only
            `git fetch` is run) and diffs the baseline commit against the
            live branch (or --branch pts for the test server). Reports the
            game names this add-on uses that disappeared from the API
            documentation or the UI source, changed source files that define
            names we use or functions we hook, and a new API version.
  addons    For every add-on in DependsOn / OptionalDependsOn that is
            installed: its version against the baseline, and every function
            or field we call on it (LibX.Name / LibX:Name) that its source no
            longer defines.
  conflicts Other installed add-ons that hook the same functions we hook,
            define the same globals or control names, or are known to clash
            (the original KelaPadUI).

Usage:
    python _tools/compat_scan.py game [--branch live|pts]
    python _tools/compat_scan.py addons
    python _tools/compat_scan.py conflicts
    python _tools/compat_scan.py all [--json] [--out report.json]
    python _tools/compat_scan.py accept     # record the current state as the baseline

Development helper only; ESO does not load it.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lua_names  # noqa: E402  (shares the Lua parser and manifest reader)

ROOT = lua_names.ROOT
ADDONS = ROOT.parent
ESO = lua_names.ESO_SOURCE
MANIFEST = lua_names.MANIFEST
BASELINE = ROOT / ".claude" / "factory" / "compat-baseline.json"
OWN_NAME = ROOT.name
# Add-ons that must never be loaded beside this one (AGENTS.md "Add-on identity").
KNOWN_CLASHES = {"KelaPadUI": "the abandoned original; both define the KelaPadUI global (and before 3.0.2 both wrote kpuiSavedVariables)"}
HOOK_CALL = re.compile(r"\b(SecurePostHook|ZO_PreHook|ZO_PostHook|ZO_PreHookHandler|ZO_PostHookHandler)\s*\(\s*([A-Za-z_][A-Za-z0-9_.:]*)\s*,\s*\"([A-Za-z_][A-Za-z0-9_]*)\"")
TEMPLATE_CALL = re.compile(r"CreateControlFromVirtual\([^,]+,[^,]+,\s*\"([A-Za-z_][A-Za-z0-9_]*)\"")


def git(*args: str, cwd: Path = ESO) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout


def load_baseline() -> dict:
    if BASELINE.exists():
        return json.loads(BASELINE.read_text(encoding="utf-8"))
    return {}


def addon_sources() -> dict[str, str]:
    files = lua_names.manifest_lua()
    return {str(f): f.read_text(encoding="utf-8", errors="replace") for f in files if f.exists()}


def used_free_names() -> dict[str, list[str]]:
    """Free (global) names each add-on file reads, from the Lua parser."""
    script = lua_names.ensure_parser()
    files = [str(f) for f in lua_names.manifest_lua() if f.exists()]
    out = subprocess.run(["node", str(script), *files], cwd=lua_names.NODE_DIR, capture_output=True,
                         text=True, encoding="utf-8")
    parsed = json.loads(out.stdout)
    used: dict[str, list[str]] = {}
    for file, data in parsed.items():
        rel = Path(file).resolve().relative_to(ROOT).as_posix()
        for name in data.get("free", {}):
            used.setdefault(name, []).append(rel)
    return used


def our_hooks(sources: dict[str, str]) -> set[tuple[str, str]]:
    hooks = set()
    for text in sources.values():
        for _, target, method in HOOK_CALL.findall(text):
            hooks.add((target, method))
    return hooks


def doc_api_version(text: str) -> str | None:
    match = re.search(r"API Version (\d+)", text[:400])
    return match.group(1) if match else None


def doc_names(text: str) -> set[str]:
    return set(re.findall(r"^\* ([A-Za-z_][A-Za-z0-9_]*)", text, re.M))


def manifest_api_version() -> str | None:
    match = re.search(r"^## APIVersion:\s*(\d+)", MANIFEST.read_text(encoding="utf-8"), re.M)
    return match.group(1) if match else None


# ---------------------------------------------------------------- game

def check_game(branch: str, baseline: dict) -> dict:
    git("fetch", "--quiet", "origin", branch)
    head = git("rev-parse", f"origin/{branch}").strip()
    base = baseline.get("game", {}).get("commit") or git("rev-parse", "HEAD").strip()
    report = {"branch": branch, "baseline_commit": base, "head_commit": head, "changed": base != head}
    if base == head:
        report["summary"] = "No base-game UI changes since the baseline."
        return report
    doc_new = git("show", f"{head}:ESOUIDocumentation.txt")
    doc_old = git("show", f"{base}:ESOUIDocumentation.txt")
    report["api_version_old"] = doc_api_version(doc_old)
    report["api_version_new"] = doc_api_version(doc_new)
    report["manifest_api_version"] = manifest_api_version()
    removed_api = doc_names(doc_old) - doc_names(doc_new)

    used = used_free_names()
    sources = addon_sources()
    hooks = our_hooks(sources)

    changed_files = [line for line in git("diff", "--name-only", base, head).splitlines() if line.startswith("esoui/")]
    report["changed_file_count"] = len(changed_files)

    # Names defined in the old source that are gone from the new one.
    removed_defs: set[str] = set()
    touched: dict[str, list[str]] = {}
    diff = git("diff", "--unified=0", base, head, "--", "esoui")
    current_file = None
    for line in diff.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[6:]
            # The generated string tables list every string id; a renumbering is not a change.
            if "localization/" in current_file:
                current_file = None
            continue
        if not line.startswith(("+", "-")) or line.startswith(("+++", "---")):
            continue
        sign, body = line[0], line[1:]
        # Only definitions: "function X(" or "X = ...". A call or a local is not one.
        match = re.match(r"^\s*function\s+([A-Za-z_][A-Za-z0-9_.:]*)\s*\(|^\s*([A-Za-z_][A-Za-z0-9_.:]*)\s*=(?!=)", body)
        if not match:
            continue
        full = match.group(1) or match.group(2)
        parts = re.split(r"[.:]", full)
        top = parts[0]
        if top in ("self", "local") or top in lua_names.LUA_BUILTINS:
            continue
        if sign == "-" and len(parts) == 1:
            removed_defs.add(full)
        hooked = any(full in (f"{t}.{m}", f"{t}:{m}") or (t == "_G" and full == m) for t, m in hooks)
        if (top in used or hooked) and current_file:
                touched.setdefault(current_file, [])
                if full not in touched[current_file]:
                    touched[current_file].append(full)
    # One pass over the new source for every top-level definition, rather than
    # one search per removed name (the test-server diff removes thousands).
    head_defs = set(re.findall(r"^\s*(?:function\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*[=(]",
                               git("grep", "-h", "-E", r"^\s*(function\s+)?[A-Za-z_][A-Za-z0-9_]*\s*[=(]", head, "--", "esoui"),
                               re.M))
    gone = (removed_api | (removed_defs - head_defs)) & set(used)
    report["used_names_removed"] = {name: used[name] for name in sorted(gone)}
    report["changed_definitions_we_use"] = touched
    report["hooks"] = sorted(f"{t}.{m}" for t, m in hooks)
    report["summary"] = (f"{len(changed_files)} UI files changed; {len(gone)} names we use were removed; "
                         f"{len(touched)} changed files touch names we use or hook.")
    return report


# ---------------------------------------------------------------- add-ons

def manifest_dependencies() -> list[tuple[str, bool]]:
    text = MANIFEST.read_text(encoding="utf-8")
    deps = []
    for key, required in (("DependsOn", True), ("OptionalDependsOn", False)):
        match = re.search(rf"^## {key}:\s*(.+)$", text, re.M)
        if match:
            for item in match.group(1).split():
                deps.append((re.split(r"[<>=]", item)[0], required))
    return deps


def read_manifest_fields(folder: Path) -> dict:
    for candidate in [folder / f"{folder.name}.txt", folder / f"{folder.name}.addon"]:
        if candidate.exists():
            text = candidate.read_text(encoding="utf-8", errors="replace")
            fields = {}
            for key in ("Version", "AddOnVersion", "APIVersion"):
                match = re.search(rf"^## {key}:\s*(.+?)\s*$", text, re.M)
                if match:
                    fields[key] = match.group(1)
            return fields
    return {}


def check_addons(baseline: dict) -> dict:
    known = baseline.get("addons", {})
    sources = addon_sources()
    all_text = "\n".join(sources.values())
    results = []
    for name, required in manifest_dependencies():
        folder = ADDONS / name
        entry = {"addon": name, "required": required, "installed": folder.is_dir()}
        if not folder.is_dir():
            results.append(entry)
            continue
        fields = read_manifest_fields(folder)
        entry.update(fields)
        before = known.get(name, {})
        entry["changed"] = bool(before) and before.get("AddOnVersion", before.get("Version")) != fields.get("AddOnVersion", fields.get("Version"))
        entry["new"] = not before
        # Every Name we call as Global.Name or Global:Name, for the globals this add-on owns.
        lib_text = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in folder.rglob("*.lua"))
        owned = set(re.findall(r"^([A-Za-z_][A-Za-z0-9_]*)\s*=", lib_text, re.M)) | {name}
        missing = []
        for global_name in sorted(owned):
            for member in sorted(set(re.findall(rf"\b{re.escape(global_name)}[.:]([A-Za-z_][A-Za-z0-9_]*)", all_text))):
                defined = re.search(rf"(?:[.:]|\bfunction\s+[A-Za-z_][A-Za-z0-9_]*[.:]|^\s*){re.escape(member)}\s*=|function\s+[A-Za-z_][A-Za-z0-9_]*[.:]{re.escape(member)}\s*\(|[{{,]\s*{re.escape(member)}\s*=", lib_text, re.M)
                if not defined:
                    missing.append(f"{global_name}.{member}")
        entry["members_not_found"] = missing
        results.append(entry)
    changed = [r["addon"] for r in results if r.get("changed")]
    missing = [r["addon"] for r in results if r.get("members_not_found")]
    return {"addons": results, "summary": f"{len(results)} dependencies; changed since baseline: {changed or 'none'}; "
                                          f"calls not found: {missing or 'none'}."}


# ---------------------------------------------------------------- conflicts

def check_conflicts() -> dict:
    sources = addon_sources()
    hooks = our_hooks(sources)
    hook_keys = {f"{t}.{m}" for t, m in hooks}
    own_globals = set()
    for text in sources.values():
        own_globals.update(re.findall(r"^((?:Kela|KPUI_|KELA_)[A-Za-z0-9_]*)\s*=", text, re.M))
        own_globals.update(re.findall(r"^function ((?:Kela|KPUI_|KELA_)[A-Za-z0-9_]*)\s*\(", text, re.M))
    own_controls = set()
    for path in ROOT.rglob("*.xml"):
        own_controls.update(re.findall(r'name="((?:Kela|KPUI_|KELA_)[A-Za-z0-9_]*)"', path.read_text(encoding="utf-8", errors="replace")))
    shared_hooks: dict[str, list[str]] = {}
    global_clashes: dict[str, list[str]] = {}
    control_clashes: dict[str, list[str]] = {}
    clashes = []
    for folder in sorted(p for p in ADDONS.iterdir() if p.is_dir() and p.name != OWN_NAME):
        if folder.name in KNOWN_CLASHES:
            clashes.append({"addon": folder.name, "reason": KNOWN_CLASHES[folder.name]})
        for path in folder.rglob("*.lua"):
            text = path.read_text(encoding="utf-8", errors="replace")
            for _, target, method in HOOK_CALL.findall(text):
                key = f"{target}.{method}"
                if key in hook_keys:
                    shared_hooks.setdefault(key, [])
                    if folder.name not in shared_hooks[key]:
                        shared_hooks[key].append(folder.name)
            for name in re.findall(r"^((?:Kela|KPUI_|KELA_)[A-Za-z0-9_]*)\s*=", text, re.M):
                if name in own_globals:
                    global_clashes.setdefault(name, []).append(folder.name)
        for path in folder.rglob("*.xml"):
            for name in re.findall(r'name="([A-Za-z_][A-Za-z0-9_]*)"', path.read_text(encoding="utf-8", errors="replace")):
                if name in own_controls:
                    control_clashes.setdefault(name, []).append(folder.name)
    return {
        "known_clashes": clashes,
        "shared_hooks": shared_hooks,
        "global_clashes": global_clashes,
        "control_clashes": control_clashes,
        "summary": (f"{len(clashes)} known clashes installed; {len(shared_hooks)} hooked functions also hooked by other "
                    f"add-ons; {len(global_clashes)} global and {len(control_clashes)} control name clashes."),
    }


# ---------------------------------------------------------------- baseline

def accept(branch: str) -> dict:
    head = git("rev-parse", f"origin/{branch}").strip() or git("rev-parse", "HEAD").strip()
    doc = git("show", f"{head}:ESOUIDocumentation.txt")
    addons = {}
    for name, _ in manifest_dependencies():
        folder = ADDONS / name
        if folder.is_dir():
            addons[name] = read_manifest_fields(folder)
    baseline = {"game": {"branch": branch, "commit": head, "api_version": doc_api_version(doc)}, "addons": addons}
    BASELINE.parent.mkdir(parents=True, exist_ok=True)
    BASELINE.write_text(json.dumps(baseline, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return {"summary": f"Baseline written to {BASELINE.relative_to(ROOT).as_posix()}", "baseline": baseline}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("check", choices=["game", "addons", "conflicts", "all", "accept"])
    parser.add_argument("--branch", default="live", help="base-game branch to compare (live or pts)")
    parser.add_argument("--json", action="store_true", help="print the full report as JSON")
    parser.add_argument("--out", type=Path, help="also write the full JSON report to this file")
    args = parser.parse_args()
    baseline = load_baseline()

    if args.check == "accept":
        result = accept(args.branch)
    else:
        result = {}
        if args.check in ("game", "all"):
            result["game"] = check_game(args.branch, baseline)
        if args.check in ("addons", "all"):
            result["addons"] = check_addons(baseline)
        if args.check in ("conflicts", "all"):
            result["conflicts"] = check_conflicts()
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result, indent=1), encoding="utf-8")
    if args.json:
        print(json.dumps(result, indent=1))
    else:
        if "summary" in result:
            print(result["summary"])
        for key, part in result.items():
            if isinstance(part, dict) and "summary" in part:
                print(f"{key}: {part['summary']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
