#!/usr/bin/env python3
"""Find undefined names and unwanted globals in KelaPadUI Enhanced Lua files.

A Lua name that is neither local nor defined anywhere (the game API, the
base-game UI source, Lua's own library, this add-on, or an optional add-on)
is nil at run time and fails silently: a typo, a helper that moved to another
file, a constant that does not exist. A global assigned outside the add-on's
own prefixes (Kela, KPUI_, KELA_) leaks into every other add-on.

A global assignment is flagged unless it is a named exception (ALLOWED_GLOBALS)
or a prefixed name that some add-on file declares at file scope. A prefixed
name first assigned inside a function or block is a leak: declare it local, or
declare it at file scope if other files need it. Names that must stay global
but do not fit the rule are listed in the baseline.

Usage:
    python _tools/lua_names.py                 # Lua files changed since HEAD
    python _tools/lua_names.py --all           # every Lua file in the manifest
    python _tools/lua_names.py file.lua ...    # these files

Prints one line per file and exits 1 when anything is undefined or a global
is not allowed. Needs Node.js; the Lua parser (luaparse) is installed into
_tools/.node on first use. Development helper only; ESO does not load it.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "_tools"
NODE_DIR = TOOLS / ".node"
ESO_SOURCE = ROOT.parents[2] / "esoui-sourcecode"
MANIFEST = ROOT / "KelaPadUIEnhanced.txt"

# A global with one of these prefixes is deliberate only when the add-on also
# declares it at file scope (a top-level assignment or function) in some file.
# A prefixed name first assigned inside a function or block is a leak.
ALLOWED_GLOBAL_PREFIXES = ("Kela", "KPUI_", "KELA_")
# Named globals that are deliberate on their own. SafeAddString and the
# ZO_CRAFTING_TOOLTIP_STYLES copy are the documented exceptions in AGENTS.md
# ("Do not own globals the game defines"); kpuiSavedVariables is the saved-variables
# table that ESO creates from the manifest.
ALLOWED_GLOBALS = {"SafeAddString", "ZO_CRAFTING_TOOLTIP_STYLES", "kpuiSavedVariables"}
# Findings in code written before this check, by file: only new ones fail.
BASELINE = TOOLS / "lua_names_baseline.json"
LUA_BUILTINS = {
    "_G", "assert", "error", "ipairs", "pairs", "next", "pcall", "select", "setmetatable", "getmetatable",
    "rawget", "rawset", "rawequal", "tonumber", "tostring", "type", "unpack", "xpcall", "string", "table",
    "math", "os", "debug", "coroutine", "load", "loadstring", "print",
}
# Optional add-ons and libraries whose globals are guarded at run time.
OPTIONAL_GLOBALS = {
    "LibCombat", "LibSets", "LibGroupCombatStats", "LibFoodDrinkBuff", "LIB_FOOD_DRINK_BUFF", "LFDB_BUFF_TYPE_NONE",
    "PersonalAssistant", "CMX", "MasterMerchant", "TamrielTradeCentre", "TamrielTradeCentrePrice",
    "ArkadiusTradeTools", "LibCustomMenu", "LibItemLink", "LibDebugLogger", "USPF", "LibCharacterKnowledge",
    "LootLog", "CollectiblesTracker", "Raidificator", "kpuiSavedVariables", "ActionDurationReminder",
    "FancyActionBar", "AddCustomMenuItem", "AddCustomSubMenuItem", "LIB_ITEM_LINK",
}
# Engine globals defined in C, so neither the API list nor the Lua source names them.
ENGINE_GLOBALS = {
    "zo_strformat", "ZO_CachedStrFormat", "GuiRoot", "SKILLS_DATA_MANAGER", "GetItemQualityColor",
    "SCREEN_NARRATION_MANAGER", "ZO_GAMEPAD_INVENTORY_ACTION_DIALOG", "zo_callLater",
}

SCOPE_JS = r"""
const fs = require('fs');
const lp = require('luaparse');
const out = {};
for (const file of process.argv.slice(2)) {
  let ast;
  try {
    ast = lp.parse(fs.readFileSync(file, 'utf8'), { scope: true, luaVersion: '5.1', locations: true });
  } catch (e) {
    out[file] = { error: String(e.message || e) };
    continue;
  }
  const free = {};
  const globals = {};
  const top = {};
  const BLOCKS = ['FunctionDeclaration', 'FunctionExpression', 'IfStatement', 'WhileStatement',
    'ForNumericStatement', 'ForGenericStatement', 'DoStatement', 'RepeatStatement'];
  // depth = number of enclosing function or block bodies; 0 means file scope.
  function record(name, line, depth) {
    globals[name] = globals[name] || line;
    if (depth === 0) top[name] = top[name] || line;
  }
  (function walk(n, depth) {
    if (!n || typeof n !== 'object') return;
    if (n.type === 'AssignmentStatement') {
      for (const v of n.variables) {
        if (v.type === 'Identifier' && !v.isLocal) record(v.name, v.loc.start.line, depth);
      }
    }
    // The identifier's own flag: `function f()` assigns a local f when one is in scope.
    if (n.type === 'FunctionDeclaration' && n.identifier && n.identifier.type === 'Identifier' && !n.identifier.isLocal) {
      record(n.identifier.name, n.loc.start.line, depth);
    }
    if (n.type === 'Identifier' && n.isLocal === false) free[n.name] = free[n.name] || n.loc.start.line;
    const inner = BLOCKS.indexOf(n.type) >= 0 ? depth + 1 : depth;
    for (const k in n) {
      if (k === 'loc' || k === 'range') continue;
      const c = n[k];
      if (Array.isArray(c)) c.forEach((x) => walk(x, inner));
      else if (c && typeof c === 'object' && c.type) walk(c, inner);
    }
  })(ast, 0);
  out[file] = { free, globals, top };
}
process.stdout.write(JSON.stringify(out));
"""


def ensure_parser() -> Path:
    module = NODE_DIR / "node_modules" / "luaparse"
    if not module.exists():
        NODE_DIR.mkdir(parents=True, exist_ok=True)
        npm = "npm.cmd" if os.name == "nt" else "npm"
        subprocess.run([npm, "install", "--silent", "--prefix", str(NODE_DIR), "luaparse@0.3.1"], check=True)
    script = NODE_DIR / "scope.js"
    if not script.exists() or script.read_text(encoding="utf-8") != SCOPE_JS:
        script.write_text(SCOPE_JS, encoding="utf-8")
    return script


def known_names() -> set[str]:
    """Every name the game, its UI source, or this add-on defines (cached)."""
    doc = ESO_SOURCE / "ESOUIDocumentation.txt"
    cache = NODE_DIR / "known.json"
    stamp = f"{doc.stat().st_mtime if doc.exists() else 0}"
    if cache.exists():
        data = json.loads(cache.read_text(encoding="utf-8"))
        if data.get("stamp") == stamp:
            game = set(data["names"])
            return game | addon_globals()
    game: set[str] = set()
    if doc.exists():
        game.update(re.findall(r"^\* ([A-Za-z_][A-Za-z0-9_]*)", doc.read_text(encoding="utf-8", errors="replace"), re.M))
    source = ESO_SOURCE / "esoui"
    for path in source.rglob("*.lua") if source.exists() else []:
        text = path.read_text(encoding="utf-8", errors="replace")
        game.update(re.findall(r"^([A-Za-z_][A-Za-z0-9_]*)\s*=", text, re.M))
        game.update(re.findall(r"^\s*function ([A-Za-z_][A-Za-z0-9_]*)\s*\(", text, re.M))
        game.update(re.findall(r"\bSAS\(\s*(SI_[A-Z0-9_]+)", text))
        # Globals the UI creates inside functions (scenes, managers, fragments).
        game.update(re.findall(r"^\s+(ZO_[A-Za-z0-9_]+|[A-Z][A-Z0-9_]{2,})\s*=(?!=)", text, re.M))
    for path in source.rglob("*.xml") if source.exists() else []:
        text = path.read_text(encoding="utf-8", errors="replace")
        game.update(re.findall(r'name="([A-Za-z_][A-Za-z0-9_]*)"', text))
    NODE_DIR.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps({"stamp": stamp, "names": sorted(game)}), encoding="utf-8")
    return game | addon_globals()


def addon_globals() -> set[str]:
    names: set[str] = set()
    for path in ROOT.rglob("*.lua"):
        if any(part.startswith((".", "_")) for part in path.relative_to(ROOT).parts):
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        names.update(re.findall(r"^([A-Za-z_][A-Za-z0-9_]*)\s*=", text, re.M))
        names.update(re.findall(r"^function ([A-Za-z_][A-Za-z0-9_]*)\s*\(", text, re.M))
        names.update(re.findall(r'Add\("([A-Z0-9_]+)"', text))
        # Add-on globals defined inside a function or block.
        names.update(re.findall(r"^\s+function ((?:Kela|KPUI_|KELA_|kpui)[A-Za-z0-9_]*)\s*\(", text, re.M))
        names.update(re.findall(r"^\s+((?:Kela|KPUI_|KELA_|kpui)[A-Za-z0-9_]*)\s*=(?!=)", text, re.M))
    for path in ROOT.rglob("*.xml"):
        text = path.read_text(encoding="utf-8", errors="replace")
        names.update(re.findall(r'name="([A-Za-z_][A-Za-z0-9_]*)"', text))
    return names


def is_deliberate(name: str, declared: set[str]) -> bool:
    """True when a global assignment is a deliberate add-on global (see ALLOWED_GLOBALS)."""
    if name in ALLOWED_GLOBALS:
        return True
    return name.startswith(ALLOWED_GLOBAL_PREFIXES) and name in declared


def manifest_lua() -> list[Path]:
    files = []
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.endswith(".lua") and "$(" not in line and not line.startswith((";", "#")):
            files.append(ROOT / line)
    return files


def changed_lua() -> list[Path]:
    out = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=ROOT,
                         capture_output=True, text=True).stdout
    files = []
    for line in out.splitlines():
        name = line[3:].strip().strip('"')
        if " -> " in name:
            name = name.split(" -> ", 1)[1]
        if name.endswith(".lua") and not name.startswith("_tools/"):
            path = ROOT / name
            if path.exists():
                files.append(path)
    return files


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="*", type=Path)
    parser.add_argument("--all", action="store_true", help="check every Lua file in the manifest")
    parser.add_argument("--json", action="store_true", help="print machine-readable results")
    parser.add_argument("--update-baseline", action="store_true",
                        help="record every current finding as known (run with --all after reviewing them)")
    args = parser.parse_args()
    baseline = json.loads(BASELINE.read_text(encoding="utf-8")) if BASELINE.exists() else {}

    files = [p.resolve() for p in args.files] if args.files else (manifest_lua() if args.all else changed_lua())
    if not files:
        print("No Lua files to check.")
        return 0
    script = ensure_parser()
    # Every manifest file is parsed, so a declaration in an unchanged file still counts.
    parse_paths = sorted({str(p.resolve()) for p in files} | {str(p.resolve()) for p in manifest_lua() if p.exists()})
    result = subprocess.run(["node", str(script)] + parse_paths, cwd=NODE_DIR,
                            capture_output=True, text=True, encoding="utf-8")
    if result.returncode != 0:
        print(result.stderr.strip() or "luaparse failed", file=sys.stderr)
        return 2
    parsed = json.loads(result.stdout)
    known = known_names() | LUA_BUILTINS | OPTIONAL_GLOBALS | ENGINE_GLOBALS
    declared = set()
    for data in parsed.values():
        declared.update(data.get("top", {}))
    targets = {str(p) for p in files}

    failed = False
    report = {}
    for file, data in parsed.items():
        if file not in targets:
            continue
        rel = os.path.relpath(file, ROOT).replace("\\", "/")
        if "error" in data:
            report[rel] = {"error": data["error"]}
            failed = True
            continue
        undefined = {n: line for n, line in data["free"].items()
                     if n not in known and not n.startswith(("LIBCOMBAT_", "LIBSETS_"))}
        bad_globals = {n: line for n, line in data["globals"].items()
                       if not is_deliberate(n, declared)}
        if args.update_baseline:
            if undefined or bad_globals:
                baseline[rel] = {"undefined": sorted(undefined), "globals": sorted(bad_globals)}
            else:
                baseline.pop(rel, None)
            continue
        known_here = baseline.get(rel, {})
        undefined = {n: l for n, l in undefined.items() if n not in known_here.get("undefined", [])}
        bad_globals = {n: l for n, l in bad_globals.items() if n not in known_here.get("globals", [])}
        report[rel] = {"undefined": undefined, "globals": bad_globals}
        failed = failed or bool(undefined) or bool(bad_globals)

    if args.update_baseline:
        BASELINE.write_text(json.dumps(dict(sorted(baseline.items())), indent=1) + "\n", encoding="utf-8")
        print(f"Baseline written: {len(baseline)} files with known findings.")
        return 0

    if args.json:
        print(json.dumps(report, indent=1))
    else:
        for rel, data in report.items():
            if "error" in data:
                print(f"{rel}: PARSE ERROR {data['error']}")
                continue
            parts = []
            if data["undefined"]:
                parts.append("undefined " + ", ".join(f"{n}:{l}" for n, l in sorted(data["undefined"].items())))
            if data["globals"]:
                parts.append("global " + ", ".join(f"{n}:{l}" for n, l in sorted(data["globals"].items())))
            print(f"{rel}: " + ("; ".join(parts) if parts else "ok"))
        print("LUA NAMES FAILED" if failed else "LUA NAMES PASSED")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
