# Releasing

A version tag publishes everything: the GitHub release, the zip and the ESOUI listing.

## Steps

1. Turn the bullets in `docs/UNRELEASED.md` into a new entry at the top of `changelog.txt`
   (`major.minor.patch - mm/dd/yyyy`, then `- ` lines), and empty the list.
2. Set `## Version`, and `## AddOnVersion` to `major*10000 + minor*100 + patch`.
3. In the README's "At a glance", rename "New in the next version:" to "New in <version>:" and
   remove its two `bbcode-skip` markers. Update the rest of the README for what changed.
4. Run `python _tools\readme_bbcode.py`. It writes `README.bbcode`, the ESOUI description.
5. Run the checks:

   ```powershell
   python _tools\audit_addon.py
   python _tools\lua_names.py --all
   python _tools\esoui_rules.py --report --out .factory\esoui-report.md
   python _tools\package_addon.py
   ```

   Read the report's warnings, and list the zip's files: nothing but the add-on, the README and the
   changelog.
6. Commit, push, then push the tag `v<version>`.

The audit fails when the version, `AddOnVersion` and newest changelog entry disagree; the release
workflow also checks the tag. ESOUI rejects a version it already has.

## After a game update

Bump `## APIVersion` and add the pair to `COMPATIBLE_VERSIONS` in `_tools/esoui_compat.py`. ESOUI's
`compatible` field takes the game version (`12.1.0`), as shown in the Compatibility list on
<https://www.esoui.com/downloads/upload-update.php>; it ignores an API version without an error.
Add only versions that are live.

## README and ESOUI

`README.bbcode` is generated, so edit only `README.md`; the audit fails when they differ. Text only
for ESOUI goes in `<!-- bbcode: ... -->`, and text only for GitHub between `<!-- bbcode-skip -->` and
`<!-- /bbcode-skip -->`.

`changelog.txt` is uploaded whole, so it has no header above the newest entry. Only the newest entry
goes in the GitHub release.

## The zip

`python _tools\package_addon.py` writes `dist\KelaPadUIEnhanced-<version>.zip` (`--check` only
verifies). It holds the files listed in the manifest and in `SHIPPED_FILES`, plus the textures, and
fails on a missing file, a file type ESOUI refuses, or private information.

## GitHub Actions

| Workflow | Runs on | Does |
| --- | --- | --- |
| `ci.yml` | push, pull request, manual | Audit and package. |
| `release.yml` | tag `v*`, manual | Audit, package, GitHub release (tags only), ESOUI upload. |

Both get the game's UI source from the `live` branch of `esoui/esoui`. GitHub has no add-ons
installed, so the audit lists the rules it skipped as `NOT CHECKED`.

The upload needs the secret `ESOUI_API_KEY` (from
<https://www.esoui.com/downloads/filecpl.php?action=apitokens>) and the variable `ESOUI_ADDON_ID`
(`5044`); without them it is skipped. It goes to ESOUI's test address first and is published only
when that accepts it. Never put the key in a file or an issue.

A manual run never creates a GitHub release:

- `deploy` off (default): audit and package only.
- `deploy` on, `dry_run` on: also test the upload.
- `deploy` on, `dry_run` off: publish to ESOUI, for example after a failed upload.
