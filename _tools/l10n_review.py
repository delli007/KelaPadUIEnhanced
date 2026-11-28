#!/usr/bin/env python3
"""Show new or changed KELA strings beside their translations, with flags.

`translate_kpui_lang.py --check` proves placeholders and line breaks survive;
it cannot tell that "Bars" became gold bars or a pub. This prints every string
whose English changed since a git ref next to each locale, and flags the
mistakes machine translation made in this add-on before:

  name      a product or add-on name from the English is missing or translated
  period    the English ends a sentence and the translation does not, or the reverse
  case      a Latin-script translation starts lower-case where the English does not
  english   the translation is the English text unchanged

A flag is a reason to read the line, not a verdict. Pin a fix in OVERRIDES in
translate_kpui_lang.py, never by editing a locale file.

Usage:
    python _tools/l10n_review.py                 # strings changed since HEAD
    python _tools/l10n_review.py --ref v3.0.0    # since a tag or commit
    python _tools/l10n_review.py --flags-only    # only lines with a flag
    python _tools/l10n_review.py --ids KELA_FIGHT_STATS_  # every string with these prefixes

Development helper only; ESO does not load it.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LANG_DIR = ROOT / "kpui_lang"
LANGS = ["de", "fr", "es", "ru", "jp", "zh"]
LATIN = {"de", "fr", "es"}
ADD = re.compile(r'Add\("?(KELA_[A-Z0-9_]+)"?\s*,\s*"((?:[^"\\]|\\.)*)"')
NAMES = ["KelaPadUI", "PersonalAssistant", "LibGroupCombatStats", "LibCombat", "LibSets", "Combat Metrics",
         "Hodor Reflexes", "Master Merchant", "Tamriel Trade Centre", "Arkadius Trade Tools", "LibCharacterKnowledge",
         "Loot Log", "Collectibles Tracker", "Raidificator", "LibFoodDrinkBuff", "TTC", "ATT", "DPS", "HPS"]


def parse(text: str) -> dict[str, str]:
    return {m.group(1): m.group(2) for m in ADD.finditer(text)}


def flags(english: str, translated: str, lang: str) -> list[str]:
    found = []
    for name in NAMES:
        if name in english and name not in translated:
            found.append(f"name:{name}")
    ends = english.rstrip().endswith((".", "?", "!"))
    t_ends = translated.rstrip().endswith((".", "?", "!", "。", "？", "！"))
    if ends != t_ends:
        found.append("period")
    if lang in LATIN and english[:1].isupper() and translated[:1].islower():
        found.append("case")
    # Single words such as "Arena" or "Rotation" are often the same; sentences are not.
    if translated == english and " " in english.strip() and len(english) > 12:
        found.append("english")
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ref", default="HEAD", help="git ref to compare en.lua against")
    parser.add_argument("--ids", nargs="*", help="show every string with these id prefixes instead")
    parser.add_argument("--flags-only", action="store_true")
    args = parser.parse_args()

    current = {lang: parse((LANG_DIR / f"{lang}.lua").read_text(encoding="utf-8")) for lang in ["en", *LANGS]}
    if args.ids:
        ids = [k for k in current["en"] if k.startswith(tuple(args.ids))]
    else:
        old = subprocess.run(["git", "show", f"{args.ref}:kpui_lang/en.lua"], cwd=ROOT, capture_output=True,
                             text=True, encoding="utf-8").stdout
        before = parse(old)
        ids = [k for k, v in current["en"].items() if before.get(k) != v]

    flagged = 0
    for key in ids:
        english = current["en"][key]
        lines = []
        for lang in LANGS:
            text = current[lang].get(key, "<missing>")
            lang_flags = flags(english, text, lang) if text != "<missing>" else ["missing"]
            if lang_flags:
                flagged += 1
            if lang_flags or not args.flags_only:
                lines.append(f"  {lang}: {text}" + (f"   [{', '.join(lang_flags)}]" if lang_flags else ""))
        if lines:
            print(f"# {key}\n  en: {english}")
            print("\n".join(lines))
    print(f"{len(ids)} strings, {flagged} flagged translations.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
