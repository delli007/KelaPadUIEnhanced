#!/usr/bin/env python3
"""Summarise what Fight Stats saved, from the SavedVariables file.

Reading saved data is how "group stats are not recorded" turned out to be
"the game never sends them": every member's damage was 0. This loads the
saved variables with a real Lua interpreter and prints one line per fight
with the fields that tell whether recording works, so nobody has to read the
file by hand.

Usage:
    python _tools/sv_inspect.py            # every saved fight
    python _tools/sv_inspect.py --last 3   # the newest three

Needs a Lua 5.x interpreter (the audit finds the same one: LUA53, the
ArkadiusTradeTools export lua53.exe, or lua5.3 on PATH). Reads only.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAVED = ROOT.parents[1] / "SavedVariables" / "KelaPadUIEnhanced.lua"

SCRIPT = r"""
dofile(arg[1])
local history = kpuiSavedVariables and kpuiSavedVariables.fightStatsHistory
if not history then print("No fightStatsHistory in the saved variables.") return end
local last = tonumber(arg[2]) or #history.records
local function count(t) local n = 0 for _ in pairs(t or {}) do n = n + 1 end return n end
for i = 1, math.min(last, #history.records) do
  local r = history.records[i]
  local d = r.detail or {}
  local shared = 0
  for _, info in pairs(d.roster or {}) do if info.shared then shared = shared + 1 end end
  print(string.format("#%d %s | %s%s | %s | dmg %d dps %d | group %s dmg %d | roster %d shared %d buffs %d takenBy %d | targets %d skills %d",
    i, tostring(r.target), tostring(r.content), r.bossFight and " boss" or "", r.kind or "fight",
    r.damageOut or 0, r.dpsOut or 0, tostring(r.group), r.groupDamage or 0,
    count(d.roster), shared, count(d.memberBuffs), count(d.takenBy), #(d.targets or {}), count(d.skills)))
end
"""


def find_lua() -> str | None:
    if os.environ.get("LUA53"):
        return os.environ["LUA53"]
    bundled = ROOT.parent / "ArkadiusTradeTools" / "ArkadiusTradeToolsExports" / "lua53.exe"
    if bundled.exists():
        return str(bundled)
    return shutil.which("lua5.3") or shutil.which("lua")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--last", type=int, help="only the newest N fights")
    parser.add_argument("--file", type=Path, default=SAVED)
    args = parser.parse_args()
    lua = find_lua()
    if not lua:
        print("No Lua interpreter found (set LUA53).", file=sys.stderr)
        return 2
    if not args.file.exists():
        print(f"No saved variables at {args.file}.", file=sys.stderr)
        return 1
    with tempfile.NamedTemporaryFile("w", suffix=".lua", delete=False, encoding="utf-8") as handle:
        handle.write(SCRIPT)
        script = handle.name
    try:
        result = subprocess.run([lua, script, str(args.file), str(args.last or "")], capture_output=True,
                                text=True, encoding="utf-8", errors="replace")
    finally:
        os.unlink(script)
    print(result.stdout.rstrip() or result.stderr.rstrip())
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
