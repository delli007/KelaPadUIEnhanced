#!/usr/bin/env python3
"""Find undefined names and unwanted globals in KelaPadUI Enhanced Lua files.

A Lua name that is neither local nor defined anywhere (the game API, the
base-game UI source, Lua's own library, this add-on, or an optional add-on)
is nil at run time and fails silently: a typo, a helper that moved to another
file, a constant that does not exist.

Everything the add-on shares lives in one global table, KelaPadUI. Any other
global assignment, at file scope or inside a function, is flagged unless the
name is in ALLOWED_GLOBALS or XML_HANDLERS: make it local, or a KelaPadUI field
if other files need it. (The KELA_* string IDs are created by ZO_CreateStringId,
not by assignment, so they are not affected.)

A read of KelaPadUI.X (or KelaPadUI.X.Y when every assignment to KelaPadUI.X is
a table literal) must have a matching definition somewhere in the add-on: a
moved function is a field read, so a typo would otherwise be nil without any
undefined name. Each function is also checked against Lua 5.1's limits of 60
upvalues and 200 locals, which the Lua 5.3 syntax check does not catch.

Usage:
    python _tools/lua_names.py                 # Lua files changed since HEAD
    python _tools/lua_names.py --all           # every Lua file in the manifest
    python _tools/lua_names.py file.lua ...    # these files
    python _tools/lua_names.py --report        # every add-on global and the files that use it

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

# The only globals the add-on may assign. KelaPadUI is the one table everything
# else lives in. KelaPadUIEnhanced_SV is the saved-variables table that ESO creates
# from the manifest; kpuiSavedVariables is its pre-3.0.2 name, still declared so
# KelaPadUI.lua can move it on upgrade. SafeAddString and the ZO_CRAFTING_TOOLTIP_STYLES copy are the
# documented exceptions in AGENTS.md ("Do not own globals the game defines"), and
# getStyleHeaderLine is kept with them.
ALLOWED_GLOBALS = {
    "KelaPadUI", "KelaPadUIEnhanced_SV", "kpuiSavedVariables", "SafeAddString", "ZO_CRAFTING_TOOLTIP_STYLES", "getStyleHeaderLine",
}
# Functions the frozen XML files call by name from <OnInitialized>.
XML_HANDLERS = {
    "Kela_GamepadOptions_OnInitialize", "Kela_Sets_OnInitialize", "Kela_Sets_List_OnInitialize",
    "KPUI_GamepadTooltip_OnInitialized", "KPUI_CraftingInfo_OnInitialize", "KPUI_Graph_OnInitialize",
    "KPUI_ItemTypeGuildStat_OnInitialize", "KPUI_MainInfo_OnInitialize", "KPUI_OtherQualityInfo_OnInitialize",
    "KPUI_PreviousListings_OnInitialize", "KPUI_ProductMaterialInfo_OnInitialize",
}
# Lua 5.1 compiler limits per function (LUAI_MAXUPVALUES, LUAI_MAXVARS). Going over
# either one is a load error in game that the Lua 5.3 syntax check does not catch.
MAX_UPVALUES = 60
MAX_LOCALS = 200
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
    "LootLog", "CollectiblesTracker", "Raidificator", "KelaPadUIEnhanced_SV", "kpuiSavedVariables", "ActionDurationReminder",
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
const ROOT_TABLE = 'KelaPadUI';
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
  // KelaPadUI members: the path is "X" for KelaPadUI.X and "X.Y" for KelaPadUI.X.Y.
  const memberReads = {};
  const memberDefs = {};
  const tables = {};
  function memberPath(n) {
    if (!n || n.type !== 'MemberExpression' || n.indexer !== '.') return null;
    if (n.base.type === 'Identifier' && n.base.name === ROOT_TABLE && !n.base.isLocal) return n.identifier.name;
    const p = memberPath(n.base);
    return p && p.indexOf('.') < 0 ? p + '.' + n.identifier.name : null;
  }
  function tableKeys(prefix, value) {
    for (const f of value.fields) if (f.type === 'TableKeyString') memberDefs[prefix + f.key.name] = 1;
  }
  function define(path, value) {
    memberDefs[path] = 1;
    const isTable = !!value && value.type === 'TableConstructorExpression';
    if (path.indexOf('.') >= 0) return;
    // A member assigned only table literals is closed: its own members are checked too.
    tables[path] = tables[path] !== false && isTable;
    if (isTable) tableKeys(path + '.', value);
  }
  (function walk(n, depth) {
    if (!n || typeof n !== 'object') return;
    if (n.type === 'AssignmentStatement') {
      n.variables.forEach((v, i) => {
        if (v.type === 'Identifier' && !v.isLocal) record(v.name, v.loc.start.line, depth);
        const p = memberPath(v);
        if (p) define(p, n.init[i]);
        const value = n.init[i];
        if (v.type === 'Identifier' && v.name === ROOT_TABLE && value && value.type === 'TableConstructorExpression') {
          tableKeys('', value);
        }
      });
    }
    // The identifier's own flag: `function f()` assigns a local f when one is in scope.
    if (n.type === 'FunctionDeclaration' && n.identifier && n.identifier.type === 'Identifier' && !n.identifier.isLocal) {
      record(n.identifier.name, n.loc.start.line, depth);
    }
    if (n.type === 'FunctionDeclaration' && n.identifier && n.identifier.type === 'MemberExpression') {
      const id = n.identifier;
      const base = id.indexer === ':' ? memberPath(id.base) : null;
      const p = id.indexer === '.' ? memberPath(id) : (base ? base + '.' + id.identifier.name : null);
      if (p) define(p, null);
    }
    if (n.type === 'MemberExpression') {
      const p = memberPath(n);
      if (p) (memberReads[p] = memberReads[p] || []).push(n.loc.start.line);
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

  // Lua 5.1 limits: 200 active locals and 60 upvalues per function. The Lua 5.3
  // syntax check does not count upvalues, so resolve every name to the function
  // that declares it. A for loop holds three hidden locals.
  const funcs = [];
  let varId = 0;
  function newFn(name, line, parent) {
    const f = { name, line, parent, upvals: new Set(), active: 0, maxLocals: 0 };
    funcs.push(f);
    return f;
  }
  let fn = newFn('main chunk', 1, null);
  const scopes = [];
  function pushScope() { scopes.push({ fn, vars: [] }); }
  function popScope() { const s = scopes.pop(); s.fn.active -= s.vars.length; }
  function declare(name) {
    const s = scopes[scopes.length - 1];
    s.vars.push({ name, id: ++varId });
    s.fn.active++;
    if (s.fn.active > s.fn.maxLocals) s.fn.maxLocals = s.fn.active;
  }
  function ref(name) {
    for (let i = scopes.length - 1; i >= 0; i--) {
      const vars = scopes[i].vars;
      for (let j = vars.length - 1; j >= 0; j--) {
        if (vars[j].name !== name) continue;
        for (let f = fn; f && f !== scopes[i].fn; f = f.parent) f.upvals.add(vars[j].id);
        return;
      }
    }
  }
  function nameOf(id) {
    if (!id) return 'function';
    if (id.type === 'Identifier') return id.name;
    if (id.type === 'MemberExpression') return nameOf(id.base) + id.indexer + id.identifier.name;
    return 'function';
  }
  function each(list) { for (const x of list || []) visit(x); }
  function block(body) { pushScope(); each(body); popScope(); }
  function visit(n) {
    if (!n || typeof n !== 'object') return;
    switch (n.type) {
      case 'Identifier': ref(n.name); return;
      case 'LocalStatement': each(n.init); for (const v of n.variables) declare(v.name); return;
      case 'FunctionDeclaration': {
        if (n.identifier && n.isLocal) declare(n.identifier.name);
        else if (n.identifier) visit(n.identifier);
        const saved = fn;
        fn = newFn(nameOf(n.identifier), n.loc.start.line, saved);
        pushScope();
        for (const p of n.parameters) if (p.type === 'Identifier') declare(p.name);
        each(n.body);
        popScope();
        fn = saved;
        return;
      }
      case 'MemberExpression': visit(n.base); return;
      case 'TableKeyString': visit(n.value); return;
      case 'DoStatement': block(n.body); return;
      case 'WhileStatement': visit(n.condition); block(n.body); return;
      case 'RepeatStatement': pushScope(); each(n.body); visit(n.condition); popScope(); return;
      case 'IfStatement': for (const c of n.clauses) { visit(c.condition); block(c.body); } return;
      case 'ForNumericStatement':
        visit(n.start); visit(n.end); visit(n.step);
        pushScope(); declare(''); declare(''); declare(''); declare(n.variable.name);
        each(n.body); popScope(); return;
      case 'ForGenericStatement':
        each(n.iterators);
        pushScope(); declare(''); declare(''); declare('');
        for (const v of n.variables) declare(v.name);
        each(n.body); popScope(); return;
      case 'Chunk': block(n.body); return;
      default:
        for (const k in n) {
          if (k === 'loc' || k === 'range') continue;
          const c = n[k];
          if (Array.isArray(c)) c.forEach(visit);
          else if (c && typeof c === 'object' && c.type) visit(c);
        }
    }
  }
  visit(ast);
  const limits = funcs.map((f) => ({ name: f.name, line: f.line, upvalues: f.upvals.size, locals: f.maxLocals }));
  out[file] = { free, globals, top, memberReads, memberDefs, tables, limits };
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


def is_deliberate(name: str) -> bool:
    """True when a global assignment is allowed (see ALLOWED_GLOBALS and XML_HANDLERS)."""
    return name in ALLOWED_GLOBALS or name in XML_HANDLERS


def name_report(parsed: dict, declared: set[str]) -> dict:
    """Every global the add-on assigns: where it is set, which files read it, and its class."""
    names: dict[str, dict] = {}
    for file, data in parsed.items():
        rel = os.path.relpath(file, ROOT).replace("\\", "/")
        for name in data.get("globals", {}):
            names.setdefault(name, {"defined": [], "used": []})["defined"].append(rel)
    for file, data in parsed.items():
        rel = os.path.relpath(file, ROOT).replace("\\", "/")
        for name in data.get("free", {}):
            if name in names and rel not in names[name]["defined"]:
                names[name]["used"].append(rel)
    for name, entry in names.items():
        if is_deliberate(name):
            entry["class"] = "kept"
        elif entry["used"]:
            entry["class"] = "shared"
        else:
            entry["class"] = "one-file"
        entry["fileScope"] = name in declared
    return dict(sorted(names.items()))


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
    parser.add_argument("--report", action="store_true",
                        help="list every global the add-on assigns, with the files that use it (JSON)")
    parser.add_argument("--update-baseline", action="store_true",
                        help="record every current finding as known (run with --all after reviewing them)")
    args = parser.parse_args()
    baseline = json.loads(BASELINE.read_text(encoding="utf-8")) if BASELINE.exists() else {}

    every = args.all or args.report
    files = [p.resolve() for p in args.files] if args.files else (manifest_lua() if every else changed_lua())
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
    member_defs: set[str] = set()
    closed: dict[str, bool] = {}
    for data in parsed.values():
        declared.update(data.get("top", {}))
        member_defs.update(data.get("memberDefs", {}))
        for name, is_table in data.get("tables", {}).items():
            closed[name] = closed.get(name, True) and is_table
    targets = {str(p) for p in files}

    if args.report:
        print(json.dumps(name_report(parsed, declared), indent=1))
        return 0

    failed = False
    report = {}
    limit_findings: list[str] = []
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
        # A KelaPadUI.X read is a field read, so a typo is nil without being an undefined name.
        for path, lines in data["memberReads"].items():
            head = path.split(".", 1)[0]
            checked = "." not in path or closed.get(head, False)
            if checked and path not in member_defs:
                undefined["KelaPadUI." + path] = lines[0]
        bad_globals = {n: line for n, line in data["globals"].items()
                       if not is_deliberate(n)}
        for fn in data["limits"]:
            if fn["upvalues"] > MAX_UPVALUES or fn["locals"] > MAX_LOCALS:
                limit_findings.append(f"{rel}:{fn['line']} {fn['name']}: {fn['upvalues']} upvalues, "
                                      f"{fn['locals']} locals (Lua 5.1 allows {MAX_UPVALUES} and {MAX_LOCALS})")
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

    if limit_findings:
        failed = True
    if args.json:
        print(json.dumps({"files": report, "limits": limit_findings}, indent=1))
    else:
        for finding in limit_findings:
            print("LIMIT " + finding)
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
