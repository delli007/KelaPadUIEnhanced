#!/usr/bin/env python3
"""Generate README.bbcode (the ESOUI description) from README.md.

README.md is the source; README.bbcode is written from it so the two never
drift. ESOUI's BBCode has no tables and no [code], so (as docs/RELEASING.md
asks) tables become lists, inline code becomes Courier New in steel blue, and
every [*] item sits on its own line inside [list] / [/list].

Usage:
    python _tools/readme_bbcode.py          # write README.bbcode
    python _tools/readme_bbcode.py --check  # exit 1 when README.bbcode is out of date

Development helper only; ESO does not load it.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "README.md"
TARGET = ROOT / "README.bbcode"

HEADINGS = {
    1: "[size=4][b][color=#D4A843]{}[/color][/b][/size]",
    2: "[size=3][b][color=#D4A843]{}[/color][/b][/size]",
    3: "[size=2][b][color=#C49A45]{}[/color][/b][/size]",
}
CODE = "[font=Courier New][color=#4682B4]{}[/color][/font]"


def inline(text: str) -> str:
    """Markdown inline markup to BBCode: code, bold, italic, links."""
    parts = re.split(r"(`[^`]+`)", text)
    out = []
    for part in parts:
        if part.startswith("`") and part.endswith("`") and len(part) > 1:
            # ESOUI drops anything that looks like an HTML tag, so "<text>" loses its brackets.
            out.append(CODE.format(re.sub(r"<([A-Za-z ]+)>", r"\1", part[1:-1])))
            continue
        part = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r"[url=\2]\1[/url]", part)
        # A link to a heading on the same page has no meaning on ESOUI: keep the text.
        part = re.sub(r"\[([^\]]+)\]\(#[^)]+\)", r"\1", part)
        part = re.sub(r"\*\*(.+?)\*\*", r"[b]\1[/b]", part)
        part = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])", r"[i]\1[/i]", part)
        out.append(part)
    return "".join(out)


def table_rows(lines: list[str]) -> list[list[str]]:
    rows = []
    for line in lines:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
            continue
        rows.append(cells)
    return rows


def listing_lines(markdown: str) -> list[str]:
    """README.md lines as the ESOUI listing should see them.

    Two invisible markers let the listing differ where it must:
      <!-- bbcode-skip --> ... <!-- /bbcode-skip -->  kept out of the listing
      <!-- bbcode: markdown text -->                  a line only the listing shows
    """
    out, skipping = [], False
    for line in markdown.replace("\r\n", "\n").split("\n"):
        stripped = line.strip()
        if stripped == "<!-- bbcode-skip -->":
            skipping = True
            continue
        if stripped == "<!-- /bbcode-skip -->":
            skipping = False
            continue
        if skipping:
            continue
        only = re.fullmatch(r"<!--\s*bbcode:\s*(.*?)\s*-->", stripped)
        if only:
            out.append(line[: len(line) - len(line.lstrip())] + only.group(1))
            continue
        if stripped.startswith("<!--") and stripped.endswith("-->"):
            continue
        out.append(line)
    return out


def convert(markdown: str) -> str:
    lines = listing_lines(markdown)
    out: list[str] = []
    i = 0

    def flush_blank():
        if out and out[-1] != "":
            out.append("")

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            i += 1
            continue
        heading = re.match(r"^(#{1,3})\s+(.*)$", line)
        if heading:
            flush_blank()
            out.append(HEADINGS[len(heading.group(1))].format(inline(heading.group(2).strip())))
            out.append("")
            i += 1
            continue
        if stripped.startswith("|"):
            block = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                block.append(lines[i])
                i += 1
            rows = table_rows(block)
            header, body = rows[0], rows[1:]
            flush_blank()
            out.append("[list]")
            for row in body:
                first = inline(row[0])
                rest = " - ".join(inline(c) for c in row[1:] if c)
                if len(header) > 2:
                    rest = "; ".join(f"{inline(h)}: {inline(c)}" for h, c in zip(header[1:], row[1:]) if c)
                out.append(f"  [*] [b]{first}:[/b] {rest}" if rest else f"  [*] {first}")
            out.append("[/list]")
            out.append("")
            continue
        if stripped.startswith(">"):
            block = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                block.append(lines[i].strip()[1:].strip())
                i += 1
            flush_blank()
            out.append("[quote]" + inline(" ".join(b for b in block if b)) + "[/quote]")
            out.append("")
            continue
        list_item = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", line)
        if list_item:
            numbered = list_item.group(2)[0].isdigit()
            flush_blank()
            out.append("[list=1]" if numbered else "[list]")
            depth_stack = [len(list_item.group(1))]
            while i < len(lines):
                item = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", lines[i])
                if not item:
                    break
                indent = len(item.group(1))
                text = [item.group(3).strip()]
                i += 1
                # Continuation lines: indented further than the marker and not a new item.
                while i < len(lines) and lines[i].strip() and not re.match(r"^\s*([-*]|\d+\.)\s+", lines[i]) \
                        and (len(lines[i]) - len(lines[i].lstrip())) > indent:
                    text.append(lines[i].strip())
                    i += 1
                if indent > depth_stack[-1]:
                    out.append("  " * len(depth_stack) + "[list]")
                    depth_stack.append(indent)
                while indent < depth_stack[-1]:
                    depth_stack.pop()
                    out.append("  " * len(depth_stack) + "[/list]")
                out.append("  " * len(depth_stack) + "[*] " + inline(" ".join(text)))
                # A plain paragraph line indented under an item belongs to that item.
                while i < len(lines) and lines[i].strip() and not re.match(r"^\s*([-*]|\d+\.)\s+", lines[i]) \
                        and (len(lines[i]) - len(lines[i].lstrip())) > 0:
                    out[-1] += " " + inline(lines[i].strip())
                    i += 1
            while len(depth_stack) > 1:
                depth_stack.pop()
                out.append("  " * len(depth_stack) + "[/list]")
            out.append("[/list]")
            out.append("")
            continue
        # A paragraph: join wrapped lines.
        block = []
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#{1,3}\s|\||>|\s*([-*]|\d+\.)\s)", lines[i]):
            block.append(lines[i].strip())
            i += 1
        flush_blank()
        out.append(inline(" ".join(block)))
        out.append("")
    while out and out[-1] == "":
        out.pop()
    return "\n".join(out) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    generated = convert(SOURCE.read_text(encoding="utf-8"))
    current = TARGET.read_text(encoding="utf-8") if TARGET.exists() else ""
    if args.check:
        if current.replace("\r\n", "\n") != generated:
            print("README.bbcode is out of date: run python _tools/readme_bbcode.py")
            return 1
        print("README.bbcode matches README.md")
        return 0
    TARGET.write_text(generated, encoding="utf-8", newline="\n")
    print(f"Wrote {TARGET.name} from {SOURCE.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
