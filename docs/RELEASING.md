# Releasing

Two things are published per release: the add-on zip, and an update to the ESOUI
listing. Both are automated from a version tag. The release steps themselves are in
AGENTS.md ("Release chores wait for the release").

## Release notes

During development, each user-facing change gets one bullet in `docs/UNRELEASED.md`.
At release, those bullets become the new entry at the top of `changelog.txt`, and the
list in `docs/UNRELEASED.md` is emptied.

## ESOUI rules

ESOUI asks every upload to follow its rules and best practices
(<https://www.esoui.com/forums/showthread.php?t=10790>; see AGENTS.md "ESOUI rules"
and `docs/ESOUI_RULES.md`). `_tools/esoui_rules.py` checks them, and the audit fails
on its errors, so CI and the release workflow block a release that breaks one.

CI and the release workflow clone the game's UI source (the `live` branch of
`esoui/esoui`) to `~/esoui-sourcecode` first, so the source-based rules (hooks, XML
attributes, handlers, names, fonts) run there too. They then run
`python _tools/lua_names.py --all`, which parses every file as Lua 5.1 (the audit's own
Lua check uses 5.3). When the source or the required add-ons are missing (GitHub has no
add-ons installed), the audit prints `NOT CHECKED` with
the rules it skipped.

Before tagging, read the best-practice warnings:

```powershell
python _tools\esoui_rules.py --report --out .factory\esoui-report.md
```

The report lists every finding, then the globals each Lua file creates (from
`lua_names.py`, which needs Node.js). Fix or explain each warning before the release,
and record a decision to keep something in `docs/ESOUI_RULES.md`.

## Version rules

- `## Version` in `KelaPadUIEnhanced.txt` is `major.minor.patch`.
- `## AddOnVersion` is `major*10000 + minor*100 + patch`.
- The newest `changelog.txt` entry must use the same version.
- The release tag is `v<version>`, for example `v3.2.0`. The release workflow fails
  when the tag and the manifest disagree.

The audit (`python _tools\audit_addon.py`) checks the first three; the workflow checks the tag.

## Building the zip

```powershell
python _tools\package_addon.py
```

This writes `dist\KelaPadUIEnhanced-<version>.zip`, containing one top-level
`KelaPadUIEnhanced/` folder with the manifest and every file it lists. The archive is
deterministic: sorted entries and fixed timestamps, so the same tree always produces
the same bytes.

| Flag | Effect |
| --- | --- |
| `--check` | Build into a temporary file, verify it, and discard it. |
| `--notes <path>` | Also write the current changelog section to `<path>`; this is the GitHub release body. |
| `--esoui-changelog <path>` | Also write the whole `changelog.txt` to `<path>`; this is the ESOUI changelog field. |
| `--out <dir>` | Write the zip somewhere other than `dist\`. |

The script verifies its own output and fails when:

- the manifest is not at the archive root of the add-on folder;
- a manifest-listed file is missing;
- a development path (`_tools`, `docs`, `.git`, `.github`, `.claude`, `.factory`,
  `dist`, `__pycache__`) or file (`*.py`, `*.bbcode`, `AGENTS.md`, `TODO.md`,
  `.gitignore`, or a build artifact) leaked into the archive.

Everything else in the tree ships, so new textures and data files need no change to
the script. `changelog.txt` and `README.md` ship too; ESO ignores files the manifest
does not list.

## ESOUI listing

ESOUI numbers add-ons and accepts API updates only for an add-on that already exists.
This add-on is <https://www.esoui.com/downloads/info5044-KelaPadUIEnhanced.html>, ID
`5044`. The first upload is manual:

1. Upload `dist\KelaPadUIEnhanced-<version>.zip` through
   <https://www.esoui.com/downloads/upload-update.php>.
2. Generate an API token at <https://www.esoui.com/downloads/filecpl.php?action=apitokens>.
3. Note the numeric add-on ID from the page URL (`.../info<ID>-...`).

ESOUI accepts zip archives only; the script already produces one.

### API request

```text
POST https://api.esoui.com/addons/update
x-api-token: <token>

id=<add-on id>
version=<manifest version>
compatible=<game version, for example 12.1.0>
changelog=<the whole changelog.txt>
description=<README.bbcode>
updatefile=<the zip>
```

`https://api.esoui.com/addons/updatetest` is the test endpoint with the same fields.
The release workflow posts there first and publishes only when it is accepted, so a
malformed field fails the job without touching the listing.

`README.bbcode` is the listing's long description, uploaded with every release. It is
generated from `README.md` by `python _tools/readme_bbcode.py` in ESOUI's dialect (no
tables, inline code as `[font=Courier New][color=#4682B4]`, one `[*]` per line). The
audit fails when it is out of date.

### Changelog field

ESOUI shows the changelog as a running log on the file page, so the upload sends the
whole `changelog.txt`. Keep it in the shape ESOUI expects:

- one entry per version, `major.minor.patch - mm/dd/yyyy`, newest entry at the top;
- a bulleted list under each entry, one `- ` line per change;
- no header paragraph or version-history note above the newest entry.

The audit fails when the newest entry's version differs from the manifest, and
`--esoui-changelog` repeats that check before writing the file. Only the newest
section becomes the GitHub release body (`--notes`); the full log goes to ESOUI.

### Compatibility field

`compatible` is the game version, not the add-on API version. `12.1.0` marks the
add-on compatible with the current live build. The API version `101051` is rejected
silently, leaving the listing with no compatibility at all.

`_tools/esoui_compat.py` maps `## APIVersion` to the game version:

```powershell
python _tools\esoui_compat.py 101051     # prints 12.1.0
python _tools\esoui_compat.py --list     # the whole table
```

The release workflow runs it with `--verify`, which checks the value against
`https://api.esoui.com/addons/compatible.json` using `ESOUI_API_KEY`. A value missing
from that list fails the job before the GitHub release is created. A network failure
is only a warning; the upload then reports the problem.

When a game update lands, bump `## APIVersion` and add the matching pair to
`COMPATIBLE_VERSIONS` in `_tools/esoui_compat.py`. Take the game version from the
Compatibility selector on <https://www.esoui.com/downloads/upload-update.php>. Add only
versions that are live; adding the next one early claims compatibility with a build
the add-on has not run against.

## GitHub Actions

Two workflows live in `.github/workflows/`:

| Workflow | Trigger | Does |
| --- | --- | --- |
| `ci.yml` | push to `main` or `master`, pull requests, manual | Audit, package, upload the zip as an artifact. |
| `release.yml` | tag `v*`, or manual run | Audit, package, GitHub release (tags only), ESOUI test and upload. |

Set these once in the repository:

- **Secret** `ESOUI_API_KEY`: the token from the ESOUI API token page.
- **Variable** `ESOUI_ADDON_ID`: `5044`, from the add-on page URL.

With both present, pushing a `v<version>` tag builds the zip, creates the GitHub
release with the current changelog section as its body, validates the upload against
the ESOUI test endpoint, and publishes the same zip to ESOUI with the whole
`changelog.txt` as the changelog field. Without them the ESOUI steps are skipped with
a notice, and the GitHub release still happens.

Manual runs (Actions, Release, Run workflow) never create a GitHub release. The inputs:

- `deploy` off (the default): audits and packages only; no ESOUI call.
- `deploy` on, `dry_run` on: also validates the upload against the test endpoint.
- `deploy` on, `dry_run` off: validates, then publishes to ESOUI.

Use a manual run before tagging to check a build. To publish again without a new tag,
run it with `deploy` on. ESOUI rejects a version it already has, so bump the version first.
The workflow is serialized per ref, so two runs for the same tag cannot race.

The token is only read from the secret. Never commit it, paste it into an issue, or
add it to a workflow file.
