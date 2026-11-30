#!/usr/bin/env python3
"""Check a factory run's change from git, not from what the implementer said.

Lists the changed files from `git status`, writes them to <run>/changes.txt for
the reviewers, runs the audit, lua_names (which also parses every changed Lua
file) and the ESOUI rules (esoui_rules.py, for its best-practice warnings), and
prints one JSON object:

    {"files": [...], "gatesPass": bool, "gateOutput": "..."}

Usage:
    python _tools/factory_gates.py .factory/runs/<id>

Development helper only; ESO does not load it.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TAIL = 12  # lines of each gate's output kept in gateOutput


def changed_files() -> list[str]:
    out = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=ROOT,
                         capture_output=True, text=True, encoding="utf-8").stdout
    files = []
    for line in out.splitlines():
        name = line[3:].strip().strip('"')
        if " -> " in name:
            name = name.split(" -> ", 1)[1]
        if not name.startswith(".factory/"):
            files.append(name)
    return sorted(files)


def gate(name: str, args: list[str]) -> tuple[bool, str]:
    result = subprocess.run([sys.executable] + args, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    lines = (result.stdout + result.stderr).strip().splitlines()
    return result.returncode == 0, f"{name}: {'pass' if result.returncode == 0 else 'FAIL'}\n" + "\n".join(lines[-TAIL:])


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    run = ROOT / sys.argv[1]
    run.mkdir(parents=True, exist_ok=True)
    files = changed_files()
    (run / "changes.txt").write_text("".join(f + "\n" for f in files), encoding="utf-8")
    results = [gate("audit", ["_tools/audit_addon.py"]), gate("lua_names", ["_tools/lua_names.py"]),
               # The audit already fails on ESOUI rule errors; this gate adds the
               # best-practice warnings (credits, keybinds) to what reviewers read.
               gate("esoui_rules", ["_tools/esoui_rules.py"])]
    passed = all(ok for ok, _ in results) and bool(files)
    output = "\n\n".join(text for _, text in results)
    if not files:
        output = "No files changed (git status is clean).\n\n" + output
    print(json.dumps({"files": files, "gatesPass": passed, "gateOutput": output}, indent=1))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
