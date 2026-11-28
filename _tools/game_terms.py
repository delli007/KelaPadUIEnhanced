#!/usr/bin/env python3
"""Look up how the game itself words a term in every client language.

AGENTS.md asks for the game's own wording for game terms. This finds the
English term in the base-game string files (esoui-sourcecode/esoui/lang) and
prints each language's text for the same string id, so a translation can match
what players see in the game.

Usage:
    python _tools/game_terms.py "Mundus Stone" "Healing Done" Ultimate

An exact match (case-insensitive) is shown first; without one, up to four
short strings that contain the term. Development helper only.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LANG_DIR = ROOT.parents[2] / "esoui-sourcecode" / "esoui" / "lang"
LANGS = ["en", "de", "fr", "es", "ru", "jp", "zh"]
SAS = re.compile(r'SAS\(\s*(SI_[A-Z0-9_]+)\s*,\s*"((?:[^"\\]|\\.)*)"')


def load(code: str) -> dict[str, str]:
    path = LANG_DIR / f"{code}_client.lua"
    return {m.group(1): m.group(2) for m in SAS.finditer(path.read_text(encoding="utf-8"))} if path.exists() else {}


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    data = {code: load(code) for code in LANGS}
    for term in sys.argv[1:]:
        print(f"===== {term}")
        hits = [k for k, v in data["en"].items() if v.lower() == term.lower()]
        if not hits:
            hits = [k for k, v in data["en"].items() if term.lower() in v.lower() and len(v) < 40][:4]
        if not hits:
            print("  (not in the game's strings)")
        for key in hits[:4]:
            print(f"  {key}")
            for code in LANGS:
                print(f"    {code}: {data[code].get(key, '')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
