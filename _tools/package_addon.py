#!/usr/bin/env python3
"""Build the ESOUI-ready add-on zip.

ESOUI expects the archive to contain a single top-level folder named after the
add-on, holding the manifest and the files it lists. This script produces
`dist/<ADDON_NAME>-<version>.zip` from the working tree, verifies the result,
and can also emit the two texts a release publishes: the current version's
changelog section for the GitHub release body, and the whole `changelog.txt`
for the ESOUI changelog field.

The output is deterministic: entries are sorted and stamped with a fixed
timestamp, so the same tree always produces the same bytes.

Usage:
    python _tools/package_addon.py
    python _tools/package_addon.py --out dist --notes dist/notes.md
    python _tools/package_addon.py --esoui-changelog dist/changelog.txt
    python _tools/package_addon.py --check
This is a build helper only; ESO does not load it.
"""

import argparse
import re
import sys
import tempfile
import zipfile
from pathlib import Path

import privacy_check

ROOT = Path(__file__).resolve().parent.parent
ADDON_NAME = "KelaPadUIEnhanced"
MANIFEST = ROOT / (ADDON_NAME + ".txt")
CHANGELOG = ROOT / "changelog.txt"

# The only files that ship: these, every file the manifest lists, and the textures. A new file
# anywhere else stays out until it is listed here, so notes and tools cannot reach players.
SHIPPED_FILES = {
    MANIFEST.name,
    "README.md",
    "changelog.txt",
    # Listed in the manifest as a comment that a player can enable for a bug report.
    "kpui_core/kpui_diag.lua",
}
TEXTURE_DIR = "kpui_textures"
# ESOUI refuses scripts and programs (.bat, .sh, .exe and the like).
ALLOWED_SUFFIXES = {".lua", ".xml", ".txt", ".md", ".dds"}

ZIP_DATE = (1980, 1, 1, 0, 0, 0)
ZIP_MODE = 0o644 << 16


def read_text(path):
    return path.read_text(encoding="utf-8", errors="replace")


def manifest_metadata():
    metadata = {}
    for line in read_text(MANIFEST).splitlines():
        stripped = line.strip()
        if not stripped.startswith("##") or ":" not in stripped:
            continue
        key, value = stripped[2:].split(":", 1)
        metadata[key.strip()] = value.strip()
    return metadata


def manifest_entries():
    """Return manifest file entries, with $(language) expanded."""
    entries = []
    for line in read_text(MANIFEST).splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith(("#", ";")):
            continue
        if "$(language)" in stripped:
            entries.extend(
                path.relative_to(ROOT).as_posix()
                for path in sorted((ROOT / "kpui_lang").glob("*.lua"))
            )
            continue
        entries.append(stripped.replace("\\", "/"))
    return entries


def collect_files():
    textures = {path.relative_to(ROOT).as_posix() for path in (ROOT / TEXTURE_DIR).glob("*.dds")}
    return sorted(SHIPPED_FILES | set(manifest_entries()) | textures)


def version():
    metadata = manifest_metadata()
    match = re.fullmatch(r"(\d+\.\d+\.\d+)", metadata.get("Version", ""))
    if not match:
        raise SystemExit(
            "manifest ## Version is not major.minor.patch: {!r}".format(
                metadata.get("Version")
            )
        )
    return match.group(1)


def changelog_section(ver):
    """Return the changelog body for one version, without the version line."""
    lines = read_text(CHANGELOG).splitlines()
    body = []
    collecting = False
    for line in lines:
        if re.match(r"^{}\b".format(re.escape(ver)), line.strip()):
            collecting = True
            continue
        if collecting:
            if re.match(r"^\d+\.\d+\.\d+\b", line.strip()):
                break
            body.append(line)
    while body and not body[-1].strip():
        body.pop()
    return "\n".join(body).strip()


def changelog_text():
    """Return the whole changelog, which is what ESOUI shows on the file page.

    ESOUI wants a running log: each version with its date, then a bulleted list,
    newest entry first. The file is already kept in that shape, so it is sent
    as-is after normalising line endings.
    """
    text = read_text(CHANGELOG).replace("\r\n", "\n").replace("\r", "\n").strip()
    if not text:
        raise SystemExit("changelog.txt is empty")
    first = next(line.strip() for line in text.splitlines() if line.strip())
    ver = version()
    if not re.match(r"^{}\b".format(re.escape(ver)), first):
        raise SystemExit(
            "changelog.txt must start with the manifest version {}: {!r}".format(ver, first)
        )
    return text


def build_zip(destination, files):
    ver = version()
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as archive:
        for relative in files:
            info = zipfile.ZipInfo("{}/{}".format(ADDON_NAME, relative), date_time=ZIP_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = ZIP_MODE
            archive.writestr(info, (ROOT / relative).read_bytes())
    return ver


def verify_zip(path, files):
    """Fail loudly if the archive is not what ESOUI and ESO expect."""
    errors = []
    listed = set(files)
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        for name in names:
            if not name.startswith(ADDON_NAME + "/"):
                errors.append("archive entry outside {}: {}".format(ADDON_NAME, name))
                continue
            relative = name[len(ADDON_NAME) + 1:]
            if Path(relative).suffix.lower() not in ALLOWED_SUFFIXES:
                errors.append("file type ESOUI does not accept: {}".format(relative))
            for kind, text in privacy_check.scan(archive.read(name)):
                errors.append("private information in {}: {}: {}".format(relative, kind, text))

        manifest_name = "{}/{}".format(ADDON_NAME, MANIFEST.name)
        if manifest_name not in names:
            errors.append("archive is missing the manifest at {}".format(manifest_name))

        for entry in manifest_entries():
            if entry not in listed:
                errors.append("manifest entry missing from archive: {}".format(entry))

        if len(names) != len(listed):
            errors.append(
                "archive entry count {} does not match {} source file(s)".format(
                    len(names), len(listed)
                )
            )
    return errors


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "dist",
                        help="output directory (default: dist/)")
    parser.add_argument("--notes", type=Path,
                        help="write the current version's changelog section here (GitHub release body)")
    parser.add_argument("--esoui-changelog", type=Path,
                        help="write the full changelog here (ESOUI changelog field)")
    parser.add_argument("--check", action="store_true",
                        help="build into a temporary file, verify, and discard")
    args = parser.parse_args()

    if not MANIFEST.exists():
        raise SystemExit("manifest not found: {}".format(MANIFEST))
    ver = version()
    files = collect_files()
    missing = [name for name in files if not (ROOT / name).is_file()]
    if missing:
        raise SystemExit("missing file(s): {}".format(", ".join(missing)))
    if MANIFEST.name not in files:
        raise SystemExit("manifest is excluded from the archive: {}".format(MANIFEST.name))

    if args.check:
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "check.zip"
            build_zip(target, files)
            errors = verify_zip(target, files)
            size = target.stat().st_size
    else:
        args.out.mkdir(parents=True, exist_ok=True)
        target = args.out / "{}-{}.zip".format(ADDON_NAME, ver)
        build_zip(target, files)
        errors = verify_zip(target, files)
        size = target.stat().st_size

    if errors:
        print("PACKAGE FAILED ({} issue(s))".format(len(errors)))
        for error in errors:
            print(" -", error)
        return 1

    print("Add-on: {} {}".format(ADDON_NAME, ver))
    print("Files: {}".format(len(files)))
    print("Zip size: {} bytes".format(size))
    if not args.check:
        print("Archive: {}".format(target))

    if args.notes:
        body = changelog_section(ver)
        if not body:
            print("WARNING: no changelog section for {}".format(ver))
        args.notes.parent.mkdir(parents=True, exist_ok=True)
        args.notes.write_text(body + "\n", encoding="utf-8", newline="\n")
        print("Release notes: {}".format(args.notes))

    if args.esoui_changelog:
        text = changelog_text()
        args.esoui_changelog.parent.mkdir(parents=True, exist_ok=True)
        args.esoui_changelog.write_text(text + "\n", encoding="utf-8", newline="\n")
        print("ESOUI changelog: {}".format(args.esoui_changelog))

    return 0


if __name__ == "__main__":
    sys.exit(main())
