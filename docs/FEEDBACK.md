# ESOUI comments on GitHub

`_tools/esoui_comments.py` copies comments from the ESOUI listing into GitHub, so one tracker holds
all feedback. `.github/workflows/esoui-comments.yml` runs it daily at 06:00 UTC and on demand
(`dry_run` writes nothing). It never posts to ESOUI.

## Where a comment goes

The first match wins:

| Comment | Result |
| --- | --- |
| Contains `#<number>` | A comment on that issue. |
| Quotes a comment already filed as an issue | A comment on that issue. |
| Contains `#bug`, `#enhancement`, `#request` or `#issue` | A new issue with the `esoui` label and the tag's label. |
| Anything else | A comment on the "ESOUI comments feed" issue, which mentions the owner. |

ESOUI does not say which comment a quote came from, so quotes are matched by author and the first
160 characters. An unusual quote goes to the feed.

## How it remembers

- The feed issue (label `esoui-feed`) holds `<!-- esoui-last-seen:<id> -->`, the newest comment
  handled. Only newer comments are read. Without the marker, the next run starts from the newest
  comment and files nothing.
- Everything filed ends with `<!-- esoui-comment:<id> -->`, so a second run does not file it again.

## Running it

It needs `gh`, signed in with access to issues:

```powershell
python _tools\esoui_comments.py --check
```

`--check` writes nothing. `--pages` sets how many pages to read (default 5) and `--max-new` how many
comments to file in one run (default 10). `--from-file page.html` reads a saved page.

## Answering

Answer on GitHub, and on ESOUI too, because the reporter may not see GitHub. Close the issue when
the fix ships, and name the version.
