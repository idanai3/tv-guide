#!/usr/bin/env python3
"""Cross-check the sport list in data.json against Sport 5's broadcast sheet.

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
so a warning means: confirm with a second source (sport1.maariv.co.il round list), not
"copy the sheet". Exit code 1 when there is any warning, 2 when the sheet can't be read.
"""
import html
import json
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
SHEET = "https://www.sport5.co.il/Ajax/GetBroadcastSheetData.aspx?date={d:%d/%m/%Y}"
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
    print("OK: every in-scope game on the sheet is in data.json with the same channel and time.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
