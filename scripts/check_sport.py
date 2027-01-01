#!/usr/bin/env python3
"""Cross-check the sport list in data.json against Sport 5's broadcast sheet and
Elitzur Netanya's own fixtures.

Usage: python3 scripts/check_sport.py [data.json] [--date YYYY-MM-DD]

Sport 5's sheet (https://www.sport5.co.il/Ajax/GetBroadcastSheetData.aspx?date=DD/MM/YYYY)
lists every Sport 5 channel and also Sport 1-4 and ONE, by day. The script:
  1. prints every in-scope game the sheet has for the date (Israeli Premier League,
     State Cup, Toto Cup, Israel national teams, Israeli clubs in Europe, Elitzur Netanya,
     Bnei Yehuda Tel Aviv football in any competition, e.g. Liga Leumit),
  2. flags each such game that is missing from data.json,
  3. flags a game in data.json whose channel or time disagrees with the sheet.

Sport 5 lists its own channels by broadcast start, usually 15-30 minutes before kickoff,
and other channels by kickoff, so a kickoff up to 35 minutes after the sheet time is fine.
The sheet is sometimes stale for Sport 1-4 (on 5.12.2026 it showed an old Sport 2 game),
so a warning there means: confirm with a second source (sport1.maariv.co.il round list), not
"copy the sheet".

Elitzur Netanya (Liga Leumit basketball) is checked separately, because most of its games are
not on a TV channel and so never appear on the sheet. Two fixture sources are read:
  - the Israeli Basketball Association's TV site (tv.ibasketball.co.il), which streams the
    league's games and has the official date and tip-off. It decides.
  - Sport 5's Liga Leumit page. It can lag behind a moved game (on 1.1.2027 it still had the
    round 15 game on 5.1 at 18:00; the association had 4.1 at 18:30), and it shows the current
    clock time for games whose hour is not set yet.
Exit code 1 when there is any warning, 2 when the sheet can't be read.
"""
import html
import json
import re
import sys
import urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
SHEET = "https://www.sport5.co.il/Ajax/GetBroadcastSheetData.aspx?date={d:%d/%m/%Y}"
IBBA_EVENTS = "https://ibba.watch.pixellot.tv/api/event/list"  # data behind tv.ibasketball.co.il
S5_LEUMIT = "https://www.sport5.co.il/liga.aspx?FolderID=1356"
S5_TEAM_GAMES = "https://www.sport5.co.il/Ajax/GetCycleTeamGamesPopup.aspx?LSnum={ls}&CycleNum=0&TeamNum={team}"
NETANYA = "אליצור נתניה"  # exact: "אליצור נתניה עירוני" is the club's youth and women's teams
IBBA_STREAM = "אתר איגוד הכדורסל (באינטרנט)"  # channel text for a game that is on no TV channel
ISRAEL = ZoneInfo("Asia/Jerusalem")
SKIP_CHANNELS = ("ספורט מובייל", "אתר ערוץ הספורט")

# Sheet name -> how the channel is written in data.json (compared after normalising).
CHANNEL_ALIASES = {
    "ערוץ הספורט": "ספורט 5",
    "ספורט 5 live": "ספורט 5 לייב",
    "ספורט 5 stars": "ספורט 5 סטארס",
    "ספורט 5 gold": "ספורט 5 גולד",
    "5max": "ספורט 5 מקס",
    "ערוץ one": "one",
    "וואן": "one",
}
SPORT5_FAMILY = ("ספורט 5",)

ABBREV = [
    ('ת"א', "תל אביב"), ("ת״א", "תל אביב"), ('ר"ג', "רמת גן"), ("ר״ג", "רמת גן"),
    ('ב"ש', "באר שבע"), ("ב״ש", "באר שבע"), ('פ"ת', "פתח תקווה"), ("פ״ת", "פתח תקווה"),
    ("י-ם", "ירושלים"), ("תקוה", "תקווה"), ("קרית", "קריית"), ("מ.ס.", "מ.ס"),
]
ISRAELI = ("מכבי", "הפועל", "בית\"ר", "בית״ר", "בני ", "עירוני", "אליצור", "ישראל", "סכנין", "אשדוד")


def norm(s):
    s = s.strip()
    for a, b in ABBREV:
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).lower()


def norm_channel(s):
    s = norm(s)
    s = CHANNEL_ALIASES.get(s, s)
    return s.replace("פלוס", "+").replace(" +", "+").replace("ספורט5", "ספורט 5")


def in_scope(text):
    t = norm(text)
    if "בני יהודה" in t and "כדורגל" in t and "נוער" not in t and "נשים" not in t:
        return True  # Bnei Yehuda Tel Aviv football, any competition (Liga Leumit, cup)
    if "ליגת העל ווינר בכדורגל" in t or "ליגת העל בכדורגל:" in t:
        return "נוער" not in t
    if any(k in t for k in ("גביע המדינה", "גביע הטוטו", "נבחרת ישראל")):
        return True
    if "נתניה" in t and ("אליצור" in t or "כדורסל" in t) and "מכבי נתניה" not in t:
        return True
    europe = ("יורוליג", "יורוקאפ", "ליגת האלופות", "ליגה אירופית", "קונפרנס", "פיב\"א", "פיבא")
    if any(k in t for k in europe) and "אפריק" not in t:
        teams = t.split(":", 1)[-1]
        return any(k.lower() in teams for k in ISRAELI)
    return False


def teams_of(text):
    part = text.split(":", 1)[-1].split(",")[0]
    return [norm(x) for x in re.split(r"\s+-\s+|\s+נגד\s+", part) if x.strip()]


def same_game(a, b):
    def key(name):
        return set(w for w in name.split() if w not in ("מכבי", "הפועל", "עירוני", "בני", "מ.ס", "הפ'"))
    if len(a) < 2 or len(b) < 2:
        return False
    return bool(key(a[0]) & key(b[0])) and bool(key(a[1]) & key(b[1]))


def minutes(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def fetch_sheet(day):
    req = urllib.request.Request(SHEET.format(d=day), headers={"User-Agent": UA})
    page = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    rows, ch = [], None
    for m in re.finditer(r'<tr class="tr-header">(.*?)</tr>|<tr[^>]*>(.*?)</tr>', page, re.S):
        if m.group(1) is not None:
            a = re.search(r'alt="([^"]*)"', m.group(1)) or re.search(r'channel-text">([^<]*)', m.group(1))
            ch = html.unescape(a.group(1)).strip() if a else None
            continue
        row = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", m.group(2)))).strip()
        tm = re.match(r"(\d{1,2}:\d{2})\s+(.*)", row)
        if ch and tm and ch not in SKIP_CHANNELS:
            rows.append((ch, tm.group(1).zfill(5), tm.group(2)))
    return rows


def get(url, body=None):
    headers = {"User-Agent": UA}
    if body is not None:
        body = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers)
    return urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")


def ibba_netanya(day):
    """Elitzur Netanya's games within 5 days of the day, from the association: [(start, home, away)]."""
    found = set()
    first, last = day.date() - timedelta(days=5), day.date() + timedelta(days=5)
    for status in ("upcoming", "live", "archived"):
        for page in range(12):
            res = json.loads(get(IBBA_EVENTS, {"page": page, "size": 50, "next": True, "count": False,
                                               "filters": {"status": status}}))["content"]
            dates = []
            for e in res["entries"]:
                ms = e.get("gameStartDate") or e.get("event_date")
                if not ms:
                    continue
                start = datetime.fromtimestamp(ms / 1000, ISRAEL)
                dates.append(start.date())
                t = e.get("eventTeams") or {}
                names = [" ".join(((t.get(k) or {}).get("name") or "").split()) for k in ("homeTeam", "awayTeam")]
                if NETANYA in names and first <= start.date() <= last:
                    found.add((start, *names))
            # upcoming runs forward in time, archived runs backward: stop once past the window
            past = dates and (min(dates) > last if status == "upcoming" else max(dates) < first)
            if past or not res.get("nextExists"):
                break
    return sorted(found)


def sport5_netanya(day):
    """Games on the day from Sport 5's Liga Leumit page: [(time, home, away)].

    Time is None when the hour is not set yet or the game was already played."""
    page = get(S5_LEUMIT)
    ls = re.search(r"cycle-games-(\d+)", page)
    team = re.search(r'<option value="(\d+)">' + NETANYA + "</option>", page)
    if not ls or not team:
        raise ValueError("league or team id not found (layout change)")
    table = get(S5_TEAM_GAMES.format(ls=ls.group(1), team=team.group(1)))
    if NETANYA not in table:
        raise ValueError("empty fixture list (layout change)")
    now = datetime.now(ISRAEL)
    found = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", table, re.S):
        row = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", row))).strip()
        played = re.match(r"(.+?) - (.+?) \d+:\d+ (\d\d\.\d\d\.\d\d)\b", row)
        if played and datetime.strptime(played.group(3), "%d.%m.%y").date() == day.date():
            found.append((None, played.group(1), played.group(2)))
            continue
        m = re.match(r"(.+?) - (.+?) \S+ (\d\d\.\d\d\.\d\d) (\d\d:\d\d)$", row)
        if not m or datetime.strptime(m.group(3), "%d.%m.%y").date() != day.date():
            continue
        tm = m.group(4)
        unset = abs(minutes(tm) - (now.hour * 60 + now.minute)) <= 2 or not 600 <= minutes(tm) <= 1320
        found.append((None if unset else tm, m.group(1), m.group(2)))
    return found


def check_netanya(day, games):
    print(f"\n{NETANYA}, {day:%d.%m.%Y}: fixtures")
    warnings, near, s5 = [], None, None
    try:
        near = ibba_netanya(day)
    except Exception as e:  # network, proxy, layout change
        warnings.append(f"NETANYA: could not read the IBBA fixtures ({e}); check them by hand")
    try:
        s5 = sport5_netanya(day)
    except Exception as e:
        warnings.append(f"NETANYA: could not read the Sport 5 fixtures ({e}); check them by hand")
    fixtures = [(f"{g[0]:%H:%M}", g[1], g[2]) for g in near or [] if g[0].date() == day.date()]
    for name, rows in (("IBBA", None if near is None else fixtures), ("Sport 5", s5)):
        for tm, home, away in rows or []:
            print(f"  {name}: {tm or 'played / hour not set'} {home} - {away}")
        if not rows:
            print(f"  {name}: " + ("could not be read" if rows is None else "no game"))
    if fixtures and s5 and s5[0][0] and s5[0][0] != fixtures[0][0]:
        print("  NOTE: the two sources disagree on the hour. The association (IBBA) decides.")
    if not fixtures:
        for tm, home, away in s5 or []:
            moved = [g for g in near or [] if same_game([norm(home), norm(away)], [norm(g[1]), norm(g[2])])]
            if moved:
                print(f"  NOTE: Sport 5 is out of date, IBBA has this game on {moved[0][0]:%d.%m %H:%M}")
            else:  # the association adds a game to its list only some days ahead
                fixtures.append((tm, home, away))
                print("  NOTE: only Sport 5 has this game; confirm the day and hour with another source")
    mine = [g for g in games if NETANYA in g["teams"] and "נוער" not in g.get("comp", "")]
    if near is None and s5 is None:
        return warnings
    for tm, home, away in fixtures:
        if not mine:
            warnings.append(f"MISSING in data.json: {tm or 'hour not set'} {home} - {away}; if it is on no TV "
                            f"channel, add it with channel '{IBBA_STREAM}'")
        elif tm and abs(minutes(mine[0]["time"]) - minutes(tm)) > 5:
            warnings.append(f"TIME differs: data.json {mine[0]['time']} vs fixtures {tm} for {mine[0]['teams']}")
    if mine and not fixtures:
        warnings.append(f"NOT in the fixtures for this day: {mine[0]['teams']} (moved or postponed?)")
    return warnings


def main():
    args = sys.argv[1:]
    path = "data.json"
    day = None
    if "--date" in args:
        i = args.index("--date")
        day = datetime.strptime(args[i + 1], "%Y-%m-%d")
        del args[i:i + 2]
    if args:
        path = args[0]
    data = json.load(open(path, encoding="utf-8"))
    if day is None:
        day = datetime.strptime(data["date"], "%Y-%m-%d")
    try:
        rows = fetch_sheet(day)
    except Exception as e:  # network, proxy, layout change
        print(f"ERROR: could not read the Sport 5 sheet: {e}")
        return 2
    if not rows:
        print("ERROR: the Sport 5 sheet came back empty (layout change or past date).")
        return 2

    games = [g for g in data.get("sport", []) if g.get("teams")]
    warnings = []
    seen = set()
    print(f"Sport 5 sheet, {day:%d.%m.%Y}: in-scope games")
    for ch, tm, text in rows:
        if not in_scope(text):
            continue
        key = (tm, text)
        if key in seen:  # the same game is often listed on two channels
            continue
        seen.add(key)
        print(f"  {tm} {ch}: {text}")
        sheet_teams = teams_of(text)
        match = [g for g in games if same_game(sheet_teams, teams_of(g["teams"]))]
        if not match:
            warnings.append(f"MISSING in data.json: {tm} {ch}: {text}")
            continue
        g = match[0]
        if norm_channel(g["channel"]) != norm_channel(ch) and g["channel"] != "יפורסם בהמשך":
            warnings.append(f"CHANNEL differs: data.json '{g['channel']}' vs sheet '{ch}' for {g['teams']}")
        delta = minutes(g["time"]) - minutes(tm)
        allowed = (0, 35) if norm_channel(ch).startswith(SPORT5_FAMILY) else (-5, 5)
        if not allowed[0] <= delta <= allowed[1]:
            warnings.append(f"TIME differs: data.json {g['time']} vs sheet {tm} ({ch}) for {g['teams']}")

    warnings += check_netanya(day, games)

    for g in games:
        if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", g.get("time", "")):
            warnings.append(f"BAD time format: {g}")
    times = [g["time"] for g in games]
    if times != sorted(times):
        warnings.append("ORDER: sport list is not sorted by time")

    print()
    if warnings:
        print("WARNINGS (confirm each with a second source before publishing):")
        for w in warnings:
            print("  " + w)
        return 1
    print("OK: every in-scope game on the sheet and every Elitzur Netanya fixture is in data.json.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
