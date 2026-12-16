# Feedback pipeline

KelaPadUI Enhanced takes bug reports and feature requests in two places: GitHub
issues and the comment section of the ESOUI listing. `_tools/esoui_comments.py`
copies the ESOUI comments into GitHub so one tracker holds everything, and
`.github/workflows/esoui-comments.yml` runs it once a day.

The add-on never talks to GitHub. This is release and maintenance tooling, and it is
not in the packaged zip.

## Routing

Each new ESOUI comment is checked in this order, and the first rule that matches wins:

| Comment | Result |
| --- | --- |
| Contains `#<number>`, for example `#12` | A comment on issue 12. |
| Quotes a comment already tracked in an issue | A comment on that issue. |
| Contains `#bug`, `#enhancement`, `#request` or `#issue` | A new issue with the `esoui` label and the tag's label. |
| Anything else | A comment on the "ESOUI comments feed" issue. |

So a tagged reply to a tracked comment is added to that issue, not filed as a new one.
To file it as a new issue, remove the quote. If the `#<number>` comment fails (for
example, the issue does not exist), the comment goes to the tag or feed rule; the quote
rule is not tried.

Tags are matched case-insensitively and anywhere in the comment, so "this is a
#bug, the bank row is wrong" works.

### Reply matching

ESOUI renders a quote as `Originally Posted by <author>` plus the quoted text. The
parent comment id is not in the HTML, so a quote is matched heuristically: the quoted
author must equal the tracked issue's author (when both are known), and the first 160
characters of the quoted text must appear in the issue body. The comparison ignores
case, whitespace, and URLs. Quotes shorter than 20 characters are ignored because
they match too much.

When no match is found, the comment goes to the feed issue. That is intentional: a
duplicate is cheaper than a missed report. `#<number>` is the reliable way for a user
to point at an issue, and it is checked first.

## Feed issue

The feed issue is titled `ESOUI comments feed`, carries the `esoui-feed` label, and
stays open. It collects untagged comments so they do not become issues of their own.
Each feed comment mentions the repository owner (`@<owner>`), so GitHub notifies them.

Its body holds an explanation and a cursor marker:

```text
<!-- esoui-last-seen:200213 -->
```

`esoui-last-seen` is the newest comment id that was processed. The next run only
looks at ids above it. On the very first run (no feed issue, or no marker) the cursor
is set to the newest existing comment, so the pipeline starts from there and does not
import the whole history.

- Delete the marker to reset the cursor: the next run acts as a first run and files nothing.
- Delete the issue to start over: the next run creates a new feed issue the same way.

## Duplicate protection

Every issue body, feed comment, and reply ends with a hidden marker:

```text
<!-- esoui-comment:<id> -->
```

A run skips ids that already have a marker, so a failed or re-run job does not
double-file a comment. Issues also carry:

```text
<!-- esoui-author:<name> -->
```

That marker feeds the quote matcher, because the formatted issue body is not a
byte-for-byte copy of the comment.

## Running it

The script needs the `gh` CLI, authenticated with a token that can read and write
issues, and network access to ESOUI:

```powershell
# Show what would happen without writing anything
python _tools\esoui_comments.py --check

# Process new comments
python _tools\esoui_comments.py

# Read a saved ESOUI page instead of fetching it
python _tools\esoui_comments.py --from-file page.html --check

# Another add-on, one page, for parser testing
python _tools\esoui_comments.py --addon-id 1245 --pages 1 --check
```

Options:

- `--addon-id`: defaults to `ESOUI_ADDON_ID`, then `5044`.
- `--repo` and `--owner`: default to `GITHUB_REPOSITORY` and `GITHUB_REPOSITORY_OWNER`,
  then to `delli007/KelaPadUIEnhanced`.
- `--pages`: how many comment pages are read (default 5).
- `--max-new`: how many comments one run files (default 10); the rest follow next run.
- `--from-file`: parse a saved page instead of fetching ESOUI.
- `--check`: write nothing and do not move the cursor.

## Workflow

`.github/workflows/esoui-comments.yml` runs daily at 06:00 UTC, and on demand. A
manual run takes a `dry_run` input that maps to `--check`.

It needs only:

```yaml
permissions:
  contents: read
  issues: write
```

The feed cursor lives in the issue body rather than in a repository variable, because
`GITHUB_TOKEN` can write issues but cannot write Actions variables. `ESOUI_ADDON_ID`
comes from the repository variable that the release workflow already uses.

The job is serialized with `concurrency: esoui-comments`, so two runs cannot race
over the cursor.

## Triage loop

1. Read the new `esoui`-labelled issue, or the feed issue comment.
2. Reply in the GitHub issue with the diagnosis.
3. Reply on ESOUI too, since the reporter may not watch GitHub. Quote the original
   comment so the reply is matched back to the issue.
4. Close the issue when the fix ships, and mention the version.

The pipeline copies comments one way only (ESOUI to GitHub). Answers have to be posted
on both sites, because the script never posts to ESOUI.

## Limits

- **One way.** Comments are copied; replies on GitHub are not mirrored back.
- **Heuristic replies.** ESOUI quotes do not carry a parent id, so an unusual quote
  (heavily edited, or quoting only a URL) falls back to the feed.
- **No backfill.** The first run starts at the newest comment.
- **Pagination.** Five pages by default, 15 comments per page, newest first. A busier
  listing needs a larger `--pages`.
- **Editing this file.** The audit does not read `_tools/`, and the script is not
  packaged. After editing, check it with `python -m py_compile _tools/esoui_comments.py`.
