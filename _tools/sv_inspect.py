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
    python _tools/sv_inspect.py --log 1    # fight 1's full fight log: counts per
                                           # event, and every line written to
                                           # .factory/logs/fight-1.csv

The full fight log is saved only with "Record full fight log" on (Fight Stats
settings); see kpui_features/journals/fightstats/kpui_fight_log.lua for its
format. In the CSV, "fight" is the fight within a battleground match, "code"
the stream (LibCombat callbacks by name; G a hit on a group member, D a dodge,
E a group member's effect change, S your combat state), "ms" the time since
that fight's log began, then the handler's arguments in order.

Needs a Lua 5.x interpreter (the audit finds the same one: LUA53, the
ArkadiusTradeTools export lua53.exe, or lua5.3 on PATH). Reads only.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAVED = ROOT.parents[1] / "SavedVariables" / "KelaPadUIEnhanced.lua"

SCRIPT = r"""
dofile(arg[1])
local sv = KelaPadUIEnhanced_SV or kpuiSavedVariables
local history = sv and sv.fightStatsHistory
if not history then print("No fightStatsHistory in the saved variables.") return end
local last = tonumber(arg[2]) or #history.records
local function count(t) local n = 0 for _ in pairs(t or {}) do n = n + 1 end return n end
for i = 1, math.min(last, #history.records) do
  local r = history.records[i]
  local d = r.detail or {}
  local shared = 0
  for _, info in pairs(d.roster or {}) do if info.shared then shared = shared + 1 end end
  local log = r.log and string.format(" | log %d events %.0f KB%s", r.log.events or 0, (r.log.bytes or 0) / 1024,
    r.log.truncated and " (cut)" or "") or ""
  local healedBy, synergies = 0, 0
  for _, e in pairs(d.healingIn or {}) do healedBy = healedBy + (e.heal or 0) end
  for _, e in pairs(d.synergies or {}) do synergies = synergies + (e.count or 0) end
  print(string.format("#%d %s | %s%s | %s | dmg %d dps %d | group %s dmg %d | roster %d shared %d buffs %d takenBy %d | targets %d skills %d | healedBy %d (%d) synergies %d recaps %d%s",
    i, tostring(r.target), tostring(r.content), r.bossFight and " boss" or "", r.kind or "fight",
    r.damageOut or 0, r.dpsOut or 0, tostring(r.group), r.groupDamage or 0,
    count(d.roster), shared, count(d.memberBuffs), count(d.takenBy), #(d.targets or {}), count(d.skills),
    count(d.healingIn), healedBy, synergies, #(d.recaps or {}), log))
end
"""

# Writes one fight's full fight log as CSV and prints event counts per stream.
LOG_SCRIPT = r"""
dofile(arg[1])
local sv = KelaPadUIEnhanced_SV or kpuiSavedVariables
local history = sv and sv.fightStatsHistory
local r = history and history.records[tonumber(arg[2])]
if not r then print("No saved fight #" .. arg[2] .. ".") os.exit(1) end
local log = r.log
if type(log) ~= "table" or type(log.chunks) ~= "table" then
  print("Fight #" .. arg[2] .. " has no full fight log (turn on Record full fight log).") os.exit(1)
end
local names = {}
for name, value in arg[4]:gmatch("([%w_]+)=(%d+)") do names["L" .. value] = name end
local out = assert(io.open(arg[3], "w"))
out:write("fight,code,ms,args\n")
local starts, fight, nextStart = log.fightStarts or { 1 }, 0, 1
local counts, order = {}, {}
for index, chunk in ipairs(log.chunks) do
  if starts[nextStart] == index then fight = fight + 1 nextStart = nextStart + 1 end
  for line in chunk:gmatch("[^;]+") do
    local code, rest = line:match("^([^,]*),(.*)$")
    local name = names[code] or code
    if not counts[name] then counts[name] = 0 order[#order + 1] = name end
    counts[name] = counts[name] + 1
    out:write(fight, ",", name, ",", rest, "\n")
  end
end
out:close()
print(string.format("Fight #%s %s: %d events, %.0f KB%s, %d fight(s)", arg[2], tostring(r.target), log.events or 0,
  (log.bytes or 0) / 1024, log.truncated and ", cut at the size limit" or "", fight))
table.sort(order, function(a, b) return counts[a] > counts[b] end)
for _, name in ipairs(order) do print(string.format("  %-34s %d", name, counts[name])) end
print("Written: " .. arg[3])
"""


def find_lua() -> str | None:
    if os.environ.get("LUA53"):
        return os.environ["LUA53"]
    bundled = ROOT.parent / "ArkadiusTradeTools" / "ArkadiusTradeToolsExports" / "lua53.exe"
    if bundled.exists():
        return str(bundled)
    return shutil.which("lua5.3") or shutil.which("lua")


def libcombat_names() -> str:
    """LIBCOMBAT_EVENT_<NAME>=<n> pairs from LibCombat's own source, for the log's L<n> codes."""
    pairs = []
    for path in (ROOT.parent / "LibCombat").glob("*.lua"):
        text = path.read_text(encoding="utf-8", errors="replace")
        for name, value in re.findall(r"(LIBCOMBAT_EVENT_[A-Z_]+)\s*=\s*(\d+)", text):
            if name not in ("LIBCOMBAT_EVENT_MIN", "LIBCOMBAT_EVENT_MAX"):
                pairs.append(f"{name.replace('LIBCOMBAT_EVENT_', '')}={value}")
    return " ".join(pairs)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--last", type=int, help="only the newest N fights")
    parser.add_argument("--log", type=int, metavar="N", help="write fight N's full fight log as CSV")
    parser.add_argument("--out", type=Path, help="where --log writes (default .factory/logs/fight-N.csv)")
    parser.add_argument("--file", type=Path, default=SAVED)
    args = parser.parse_args()
    lua = find_lua()
    if not lua:
        print("No Lua interpreter found (set LUA53).", file=sys.stderr)
        return 2
    if not args.file.exists():
        print(f"No saved variables at {args.file}.", file=sys.stderr)
        return 1
    if args.log:
        out = args.out or ROOT / ".factory" / "logs" / f"fight-{args.log}.csv"
        out.parent.mkdir(parents=True, exist_ok=True)
        body, run_args = LOG_SCRIPT, [str(args.file), str(args.log), str(out), libcombat_names()]
    else:
        body, run_args = SCRIPT, [str(args.file), str(args.last or "")]
    with tempfile.NamedTemporaryFile("w", suffix=".lua", delete=False, encoding="utf-8") as handle:
        handle.write(body)
        script = handle.name
    try:
        result = subprocess.run([lua, script] + run_args, capture_output=True,
                                text=True, encoding="utf-8", errors="replace")
    finally:
        os.unlink(script)
    print(result.stdout.rstrip() or result.stderr.rstrip())
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
