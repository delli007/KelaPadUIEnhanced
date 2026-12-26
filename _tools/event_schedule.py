#!/usr/bin/env python3
"""Update kpui_data/kpui_event_schedule.lua from ESO's official news.

Reads the news feed the game launcher uses, then the event posts and monthly
"Survival Guide" posts it links to. The site puts an age check in front of its
posts, which two cookies answer. When the site cannot be read, the same posts are
taken from Steam's public news API.

The dates are written in ordinary sentences, so a post is only trusted when
everything it says agrees: see `judge`. Trusted dates go into the schedule. The
others are left out and reported, and with --issues each opens one GitHub issue.

To set dates by hand, edit the schedule and start the line's comment with "manual":
this tool never changes such a line.

Usage:
    python _tools/event_schedule.py            update the schedule
    python _tools/event_schedule.py --check    print what would change, write nothing
    python _tools/event_schedule.py --issues   also open issues for unclear dates (needs gh)
    python _tools/event_schedule.py --source steam
    python _tools/event_schedule.py --self-test
This is a development tool only; ESO does not load it.
"""

import argparse
import datetime as dt
import email.utils
import html
import json
import re
import subprocess
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEDULE = ROOT / "kpui_data" / "kpui_event_schedule.lua"

FEED_URL = "https://www.elderscrollsonline.com/en-us/rss/newspatcher"
STEAM_URL = ("https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/"
             "?appid=306130&count=60&maxlength=0&feeds=steam_community_announcements")
POST_URL = re.compile(r"https://www\.elderscrollsonline\.com/en-us/news/post/\d+")
# The answer to the site's age check: a birth date in 2000.
AGE_COOKIES = "age_gate=946702800%261798317921; APE-Age-Gate=1"
USER_AGENT = "Mozilla/5.0 (compatible; event-schedule/1.0)"


class Eastern(dt.tzinfo):
    """US Eastern time. Python on Windows has no time zone data of its own."""

    def utcoffset(self, when):
        return dt.timedelta(hours=-5) + self.dst(when)

    def dst(self, when):
        # Summer time runs from the second Sunday of March to the first Sunday of November, at 2:00.
        march, november = dt.datetime(when.year, 3, 8, 2), dt.datetime(when.year, 11, 1, 2)
        start = march + dt.timedelta(days=6 - march.weekday())
        end = november + dt.timedelta(days=6 - november.weekday())
        return dt.timedelta(hours=1 if start <= when.replace(tzinfo=None) < end else 0)

    def tzname(self, when):
        return "ET"


EASTERN = Eastern()
# Every event since 2023 started and ended at this hour, and posts often leave it out.
DEFAULT_TIME = (10, 0)
LOOKBACK_DAYS = 45
KEEP_ENDED_DAYS = 60
MIN_DAYS, MAX_DAYS = 3, 35
ISSUE_LABEL = "event-dates"

MONTHS = ("January February March April May June July August September October "
          "November December").split()
WEEKDAYS = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()
DATE = (r"(?:(?P<wd{0}>" + "|".join(WEEKDAYS) + r"),?\s+)?(?P<m{0}>" + "|".join(MONTHS)
        + r")\s+(?P<d{0}>\d{{1,2}})(?!\d)(?:st|nd|rd|th)?(?:,?\s+(?P<y{0}>20\d\d))?")
RANGE = re.compile(DATE.format(1) + r"(?P<gap>[^.!?]{0,75}?)(?:\buntil\b|\bthrough\b|\bto\b|[–—-])"
                   r"[^.!?]{0,45}?" + DATE.format(2))
UNTIL = re.compile(r"\b(?:now|live|today)\b[^.!?]{0,60}?\b(?:until|through)\b[^.!?]{0,30}?" + DATE.format(1))
CLOCK = re.compile(r"\b(\d{1,2})(?::(\d\d))?\s*([AP])\.?M\.?\s+E[SD]?T\b", re.I)
HEADING = re.compile(r"^(?P<name>[^()]{4,80}?)\s*\((?P<m1>" + "|".join(MONTHS) + r")\s+(?P<d1>\d{1,2})\s*[–—-]\s*"
                     r"(?:(?P<m2>" + "|".join(MONTHS) + r")\s+)?(?P<d2>\d{1,2})\)$")

GUIDE_TITLE = re.compile(r"\bSurvival Guide\b", re.I)
EVENT_TITLE = re.compile(r"\b(event|festival|celebration|jubilee|mayhem)\b|\bduring\b", re.I)
# Mini-events have no event merchants, and an event zone has its own check in the game.
NOT_SEASONAL = re.compile(r"mini[- ]event|event zone|golden pursuit|test server|\bsale\b|free trial|"
                          r"crown (?:pack|crate|store)|patch notes|livestream|community spotlight", re.I)
WORD = r"(?:\d{4}|(?!During\b)[A-Z][\w'-]*)"
NAME = re.compile(r"\b(" + WORD + r"(?: (?:of|the|and|" + WORD + r"))*?)(?: (?:[Ii]n-[Gg]ame|PvP|PvE))* [Ee]vent\b")

ENTRY = re.compile(r'^\t\{ name = "(?P<name>[A-Za-z0-9\' -]+)", startsAt = (?P<start>\d+), endsAt = (?P<end>\d+) \},'
                   r" -- (?P<note>.*)$")
HEADER = """\
-- KelaPadUI event schedule
-- Written by _tools/event_schedule.py from the dates in ESO's official news. A daily job on
-- GitHub updates it, and DownloadEventDates.bat / DownloadEventDates.sh fetch the newest copy.
-- Read by kpui_features/mainmenu/kpui_seasonal_events.lua. Installed add-ons of any version
-- download this file, so only add fields; never rename or remove one.

local KelaPadUI = KelaPadUI

KelaPadUI.EventSchedule =
{
"""
FOOTER = "}\n\n-- End of event schedule\n"


class Post:
    def __init__(self, title, url, published, text):
        self.title = clean(title)
        self.url = url
        self.published = published
        self.text = text


class Claim:
    """One start and end date that a post gives for an event."""

    def __init__(self, name, start, end, clock, post, problems=()):
        self.name = name
        self.start = start
        self.end = end
        self.clock = clock
        self.post = post
        self.problems = list(problems)


class Entry:
    def __init__(self, name, start, end, note=None):
        self.name = name
        self.start = start
        self.end = end
        self.note = note or "{} to {} ET".format(eastern_text(start), eastern_text(end))

    @property
    def manual(self):
        return self.note.lower().startswith("manual")

    def line(self):
        return '\t{{ name = "{}", startsAt = {}, endsAt = {} }}, -- {}\n'.format(
            self.name, self.start, self.end, self.note)


def eastern_text(seconds):
    return dt.datetime.fromtimestamp(seconds, EASTERN).strftime("%Y-%m-%d %H:%M")


def to_epoch(day, clock):
    return int(dt.datetime(day.year, day.month, day.day, *clock, tzinfo=EASTERN).timestamp())


def clean(text):
    text = text.replace("\u2019", "'").replace("\u2018", "'").replace("\u00a0", " ")
    return re.sub(r"\s+", " ", text).strip()


def same_name(first, second):
    def key(name):
        return re.sub(r"[^a-z0-9 ]", "", name.lower())
    first, second = key(first), key(second)
    return first in second or second in first


# --- Reading the posts -------------------------------------------------------------------

def fetch(url, cookies=None):
    headers = {"User-Agent": USER_AGENT, "Accept": "*/*", "Accept-Language": "en-US,en"}
    if cookies:
        headers["Cookie"] = cookies
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as response:
                return response.read().decode("utf-8", errors="replace")
        except OSError as error:
            if attempt == 2:
                raise
            print("  retrying {}: {}".format(url, error))
            time.sleep(5 * (attempt + 1))


def html_lines(markup):
    """Text of an article body, one line per paragraph or heading."""
    markup = re.sub(r"<(script|style)\b.*?</\1>|<!--.*?-->", " ", markup, flags=re.S | re.I)
    markup = re.sub(r"\s+", " ", markup)
    markup = re.sub(r"</?(?:p|div|li|ul|ol|h\d|tr|td|table|section)\b[^>]*>|<br[^>]*>", "\n", markup, flags=re.I)
    text = html.unescape(re.sub(r"<[^>]+>", "", markup))
    return [line for line in map(clean, text.split("\n")) if line]


def article_lines(page):
    start = page.find('id="post-body-new"')
    if start < 0:
        raise OSError("no article body (age check or a changed page layout)")
    start = page.find(">", start) + 1
    # The related posts below the body have dates of their own.
    end = page.find('class="blogs-promo-block', start)
    return html_lines(page[start:end if end > 0 else len(page)])


def steam_lines(contents):
    contents = re.sub(r"\[/?(?:p|h\d|list|olist|\*|img|table|tr|td|th)\b[^\]]*\]|\n", "<br>", contents)
    return html_lines(re.sub(r"\[/?[a-z]+\d?(?:[= ][^\]]*)?\]", "", contents))


def is_guide(title):
    return bool(GUIDE_TITLE.search(title))


def wanted(title, summary=""):
    if is_guide(title):
        return True
    return bool(EVENT_TITLE.search(title + " " + summary)) and not NOT_SEASONAL.search(title)


def steam_posts(since):
    posts = []
    for item in json.loads(fetch(STEAM_URL))["appnews"]["newsitems"]:
        published = dt.datetime.fromtimestamp(item["date"], EASTERN).date()
        if published >= since and wanted(item["title"]):
            posts.append(Post(item["title"], item["url"], published, steam_lines(item["contents"])))
    return posts


def site_posts(since):
    posts, failed = [], []
    for item in ET.fromstring(fetch(FEED_URL)).iter("item"):
        title = clean(item.findtext("title", ""))
        url = item.findtext("link", "").strip()
        published = email.utils.parsedate_to_datetime(item.findtext("pubDate")).astimezone(EASTERN).date()
        if published < since or not wanted(title, item.findtext("description", "")):
            continue
        if not POST_URL.fullmatch(url):
            print("  skipped a link to another site: {}".format(title))
            continue
        try:
            posts.append(Post(title, url, published, article_lines(fetch(url, AGE_COOKIES))))
        except OSError as error:
            print("  could not read {}: {}".format(url, error))
            failed.append(title)
        time.sleep(1)
    return posts, failed


def load_posts(source, since):
    if source == "steam":
        return steam_posts(since)
    try:
        posts, failed = site_posts(since)
    except (OSError, ET.ParseError) as error:
        print("The ESO news feed could not be read ({}); using Steam.".format(error))
        return steam_posts(since)
    if failed:
        print("Looking for {} unread post(s) on Steam.".format(len(failed)))
        posts += [post for post in steam_posts(since) if post.title in failed]
    return posts


# --- Finding the dates -------------------------------------------------------------------

def read_date(match, index, near):
    """The date in a match, in the year closest to `near`, plus a problem or None."""
    month = MONTHS.index(match["m%d" % index]) + 1
    day = int(match["d%d" % index])
    year = match["y%d" % index]
    years = [int(year)] if year else [near.year - 1, near.year, near.year + 1]
    options = []
    for option in years:
        try:
            options.append(dt.date(option, month, day))
        except ValueError:
            pass
    if not options:
        return None, "{} {} is not a date".format(MONTHS[month - 1], day)
    value = min(options, key=lambda option: abs((option - near).days))
    weekday = match["wd%d" % index]
    if weekday and WEEKDAYS[value.weekday()] != weekday:
        return value, "{} is not a {}".format(value, weekday)
    return value, None


def event_name(post):
    """The name the post gives its event, which has to be in the title too."""
    title = post.title.lower()
    names = {}
    for line in [post.title] + post.text:
        for match in NAME.finditer(line):
            # "During the High Seas of Tamriel event": try the phrase from each word on.
            words = match[1].split(" ")
            for first in range(len(words)):
                name = " ".join(words[first:])
                if words[first] in ("of", "the", "and", "The", "This", "During") or words[first].isdigit():
                    continue
                if len(words) - first >= 2 and name.lower() in title:
                    names[name] = names.get(name, 0) + 1
                    break
    return max(names, key=lambda name: (names[name], len(name))) if names else None


def article_claims(post):
    name = event_name(post)
    if not name:
        return []
    claims, open_ends = [], []
    for line in post.text:
        clocks = {(int(hour) % 12 + (12 if half.upper() == "P" else 0), int(minute or 0))
                  for hour, minute, half in CLOCK.findall(line)}
        clock = clocks.pop() if len(clocks) == 1 else None
        found = False
        for match in RANGE.finditer(line):
            start, start_problem = read_date(match, 1, post.published)
            if not start:
                continue
            end, end_problem = read_date(match, 2, start + dt.timedelta(days=14))
            if end:
                found = True
                claims.append(Claim(name, start, end, clock, post,
                                    [p for p in (start_problem, end_problem) if p]))
        if not found:
            for match in UNTIL.finditer(line):
                end, problem = read_date(match, 1, post.published + dt.timedelta(days=14))
                if end:
                    open_ends.append(Claim(name, post.published, end, clock, post, [problem] if problem else []))
    # "Now until October 14" confirms an end date. Without a full range it is all there is.
    if not claims:
        return open_ends
    for claim in open_ends:
        if claim.end not in {other.end for other in claims}:
            claims[0].problems.append("the same post also gives {} as an end date".format(claim.end))
    return claims


def guide_claims(post):
    """Events listed as "Name (October 21 - November 4)" with a paragraph below."""
    claims = []
    for index, line in enumerate(post.text):
        match = HEADING.match(line)
        if not match:
            continue
        about = line + " " + " ".join(post.text[index + 1:index + 2])
        if NOT_SEASONAL.search(about) or not re.search(r"\bEvent\b|in-game event", about):
            continue
        name = re.sub(r"(?: (?:In-Game|PvP|PvE))* Event$", "", match["name"], flags=re.I)
        name = re.sub(r"^(?:The )?(?:20\d\d )?", "", name)
        fields = match.groupdict()
        fields.update(wd1=None, wd2=None, y1=None, y2=None, m2=fields["m2"] or fields["m1"])
        start, start_problem = read_date(fields, 1, post.published + dt.timedelta(days=14))
        if not start:
            continue
        end, end_problem = read_date(fields, 2, start + dt.timedelta(days=14))
        if end:
            claims.append(Claim(name, start, end, None, post, [p for p in (start_problem, end_problem) if p]))
    return claims


def group_claims(posts):
    groups = []
    for post in posts:
        for claim in guide_claims(post) if is_guide(post.title) else article_claims(post):
            for group in groups:
                if same_name(group[0].name, claim.name) and abs((group[0].start - claim.start).days) <= 21:
                    group.append(claim)
                    break
            else:
                groups.append([claim])
    return groups


def judge(group):
    """Return (entry, problems). The dates are trusted only when there are no problems."""
    problems = sorted({problem for claim in group for problem in claim.problems})
    ranges = {(claim.start, claim.end) for claim in group}
    if len(ranges) > 1:
        problems.append("the dates disagree: " + ", ".join("{} to {}".format(*r) for r in sorted(ranges)))
    clocks = {claim.clock for claim in group if claim.clock}
    if len(clocks) > 1:
        problems.append("more than one time of day is given")

    # The shortest name is the one without extra words from a sentence.
    name = min((claim.name for claim in group), key=len)
    if not re.fullmatch(r"[A-Za-z0-9' -]{4,60}", name):
        problems.append("the name has unexpected characters")
        name = re.sub(r"[^A-Za-z0-9' -]", "", name)[:60] or "Unknown event"

    # A guide lists its events in a fixed form. A lone sentence in an article is weaker.
    if len(group) == 1 and not is_guide(group[0].post.title):
        problems.append("the dates are given only once")

    best = group[0]
    days = (best.end - best.start).days
    if not MIN_DAYS <= days <= MAX_DAYS:
        problems.append("a length of {} days is unusual".format(days))
    lead = (best.start - min(claim.post.published for claim in group)).days
    if not -3 <= lead <= LOOKBACK_DAYS:
        problems.append("the start is {} days after the post".format(lead))

    clock = clocks.pop() if len(clocks) == 1 else DEFAULT_TIME
    return Entry(name, to_epoch(best.start, clock), to_epoch(best.end, clock)), problems


# --- The schedule file -------------------------------------------------------------------

def parse_schedule(text):
    entries = []
    if not text.startswith(HEADER) or not text.endswith(FOOTER):
        raise SystemExit("{} has an unexpected layout".format(SCHEDULE.name))
    for line in text[len(HEADER):-len(FOOTER)].splitlines():
        match = ENTRY.match(line)
        if not match:
            raise SystemExit("{} has a line this tool cannot read: {!r}".format(SCHEDULE.name, line))
        entries.append(Entry(match["name"], int(match["start"]), int(match["end"]), match["note"]))
    return entries


def render_schedule(entries):
    text = HEADER + "".join(entry.line() for entry in sorted(entries, key=lambda e: (e.start, e.name))) + FOOTER
    parse_schedule(text)
    return text


def find_entry(entries, entry):
    for other in entries:
        if same_name(other.name, entry.name) and abs(other.start - entry.start) <= 21 * 86400:
            return other
    return None


def merge(entries, trusted, now):
    """Put trusted dates in the schedule. Returns the list of changes, as text."""
    changes = []
    for entry in trusted:
        known = find_entry(entries, entry)
        if known and (known.manual or (known.start, known.end) == (entry.start, entry.end)):
            continue
        if not known and entry.end <= now:
            continue
        if known:
            entries.remove(known)
        entries.append(entry)
        changes.append("{} {}: {}".format("changed" if known else "added", entry.name, entry.note))
    if changes:
        entries[:] = [e for e in entries if e.end > now - KEEP_ENDED_DAYS * 86400]
    return changes


def open_issues(reviews):
    def gh(*args):
        return subprocess.run(["gh", *args], check=True, capture_output=True, encoding="utf-8").stdout

    gh("label", "create", ISSUE_LABEL, "--force", "--color", "fbca04",
       "--description", "Event dates the daily job could not trust")
    known = {issue["title"] for issue in json.loads(
        gh("issue", "list", "--state", "all", "--label", ISSUE_LABEL, "--limit", "500", "--json", "title"))}
    for entry, problems, urls in reviews:
        title = "Check event dates: {} ({})".format(entry.name, eastern_text(entry.start)[:7])
        if title in known:
            continue
        body = "\n".join(
            ["The daily job found dates it could not trust, so players see \"Active\" without a time left.", "",
             "Best reading: `{}`".format(entry.note), "", "Problems:"]
            + ["- " + problem for problem in problems] + ["", "Posts:"] + ["- " + url for url in urls]
            + ["", "To set the dates, add this line to `kpui_data/kpui_event_schedule.lua`, corrected as needed:", "",
               "```lua", Entry(entry.name, entry.start, entry.end, "manual: " + entry.note).line().rstrip("\n"), "```"])
        gh("issue", "create", "--title", title, "--label", ISSUE_LABEL, "--body", body)
        print("Opened issue: " + title)


def self_test():
    day = dt.date(2026, 11, 10)
    assert to_epoch(dt.date(2026, 7, 8), (10, 0)) == 1783519200 and to_epoch(dt.date(2027, 1, 6), (10, 0)) == 1799247600

    def run(*posts):
        return [judge(group) for group in group_claims([Post(t, "https://x", day, lines) for t, lines in posts])]

    title = "Clash During Whitestrake\u2019s Mayhem"
    line = "The Whitestrake's Mayhem in-game event begins Thursday, November 12 at 10AM ET, until Monday, November 23."
    guide = ("ESO's November 2026 Survival Guide", ["Whitestrake's Mayhem Event (November 12 - 23)", "Fight!"])
    [(entry, problems)] = run((title, [line]), guide)
    assert not problems, problems
    assert entry.name == "Whitestrake's Mayhem", entry.name
    assert entry.note == "2026-11-12 10:00 to 2026-11-23 10:00 ET", entry.note
    assert run((title, [line]))[0][1], "one mention alone must not be trusted"
    assert run((title, [line, line.replace("Monday", "Friday")]))[0][1], "a wrong weekday must not be trusted"
    assert run((title, [line, line.replace("Monday, November 23", "November 30")]))[0][1], "a conflict must not be trusted"
    [(entry, problems)] = run(("ESO's December 2026 Survival Guide",
                               ["New Life Festival (December 16\u2013January 6)", "An in-game event.",
                                "Domination Battlegrounds (December 2\u20139)", "A PvP mini-event."]))
    assert not problems and entry.note == "2026-12-16 10:00 to 2027-01-06 10:00 ET", (entry.note, problems)

    manual = Entry(entry.name, entry.start, entry.end + 86400, "manual: checked")
    assert parse_schedule(render_schedule([manual]))[0].manual
    assert merge([manual], [entry], entry.start) == [], "a manual line must not change"
    entries = []
    assert len(merge(entries, [entry], entry.start)) == 1 and merge(entries, [entry], entry.start) == []
    print("SELF-TEST PASSED")


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="print what would change, write nothing")
    parser.add_argument("--issues", action="store_true", help="open a GitHub issue for each unclear event")
    parser.add_argument("--source", choices=("site", "steam"), default="site")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return

    now = int(time.time())
    since = dt.datetime.fromtimestamp(now, EASTERN).date() - dt.timedelta(days=LOOKBACK_DAYS)
    entries = parse_schedule(SCHEDULE.read_text(encoding="utf-8")) if SCHEDULE.exists() else []
    posts = load_posts(args.source, since)
    print("Posts read: {}".format(len(posts)))
    if not posts:
        raise SystemExit("no event or guide post in {} days; the feed may have changed".format(LOOKBACK_DAYS))

    trusted, reviews = [], []
    for group in group_claims(posts):
        entry, problems = judge(group)
        print("{} {}: {}{}".format("TRUSTED" if not problems else "UNCLEAR", entry.name, entry.note,
                                   "" if not problems else " (" + "; ".join(problems) + ")"))
        known = find_entry(entries, entry)
        if not problems:
            trusted.append(entry)
        elif entry.end > now and not (known and known.manual):
            reviews.append((entry, problems, sorted({claim.post.url for claim in group})))

    changes = merge(entries, trusted, now)
    print("\n".join(changes) or "No changes.")
    if args.check:
        return
    if changes or not SCHEDULE.exists():
        SCHEDULE.write_text(render_schedule(entries), encoding="utf-8", newline="\n")
    if args.issues and reviews:
        open_issues(reviews)


if __name__ == "__main__":
    main()
