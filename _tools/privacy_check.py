#!/usr/bin/env python3
"""Look for private information in what this repository publishes.

Everything git tracks is public on GitHub, and the zip goes to every player. This finds
credentials, email addresses and paths from someone's own computer. The audit runs it on
the files git tracks or would add, and package_addon.py runs it on every file of the zip.

Usage:
    python _tools/privacy_check.py             # tracked files, and new ones not ignored
    python _tools/privacy_check.py --history   # every version of every file ever committed
This is a maintenance helper only; ESO does not load it.
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PATTERNS = {
    "email address": re.compile(rb"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}"),
    "path on a computer": re.compile(rb"\b[A-Za-z]:\\+(?!Program Files)\w{3,}[^\s\"'`<>|]*|/(?:home|Users)/[A-Za-z0-9._-]+"),
    "access token": re.compile(
        rb"gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{20,}|sk-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}"
        rb"|xox[abprs]-[\w-]{10,}|AIza[\w-]{30,}|eyJ[\w-]{20,}\.[\w-]{20,}"),
    "private key": re.compile(rb"-----BEGIN [A-Z ]*PRIVATE KEY"),
    "password or key": re.compile(
        rb"(?i)(?:api[_-]?key|secret|passw(?:or)?d|token)[\"']?\s*[:=]\s*[\"'][^\"'\s$]{12,}[\"']"),
}

# Public addresses that name nobody.
ALLOWED = re.compile(rb"(?:noreply@|@users\.noreply\.)", re.IGNORECASE)


def scan(data):
    """Return (kind, text) for each private-looking piece of `data` (bytes)."""
    found = []
    for kind, pattern in PATTERNS.items():
        for match in pattern.finditer(data):
            if not ALLOWED.search(match.group(0)):
                found.append((kind, match.group(0)[:60].decode("utf-8", "replace")))
    return found


def git(*args, stdin=None):
    return subprocess.run(["git", "-C", str(ROOT), *args], input=stdin, capture_output=True, check=True).stdout


def published_files():
    """Files git tracks, and new files that a commit could add."""
    names = git("ls-files", "-z", "--cached", "--others", "--exclude-standard").decode("utf-8").split("\0")
    return sorted({name for name in names if name and (ROOT / name).is_file()})


def scan_published():
    return ["{}: {}: {}".format(name, kind, text)
            for name in published_files()
            for kind, text in scan((ROOT / name).read_bytes())]


def scan_history():
    paths = {}
    for line in git("rev-list", "--objects", "--all").decode("utf-8", "replace").splitlines():
        sha, _, path = line.partition(" ")
        if path:
            paths.setdefault(sha, path)
    data = git("cat-file", "--batch", stdin="\n".join(paths).encode())
    found = set()
    position = 0
    while position < len(data):
        end = data.index(b"\n", position)
        sha, kind, size = data[position:end].decode().split()
        start, position = end + 1, end + 2 + int(size)
        if kind == "blob":
            for what, text in scan(data[start:start + int(size)]):
                found.add("{}: {}: {}".format(paths[sha], what, text))
    return sorted(found)


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--history", action="store_true", help="scan every committed version of every file")
    args = parser.parse_args()
    found = scan_history() if args.history else scan_published()
    for line in found:
        print(line)
    print("PRIVACY CHECK FAILED ({} finding(s))".format(len(found)) if found else "PRIVACY CHECK PASSED")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
