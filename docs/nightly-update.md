# העדכון הלילי: ההוראות למשימה המתוזמנת

רץ פעמיים ביום (Asia/Jerusalem), בכל ריצה ב-session חדש, בסביבת הענן "לוח שידורים (גישה לאתרי טלוויזיה)":
- 23:30: מכין את הלוח של מחר, כך שבחצות הוא כבר באתר.
- 15:30: ריצת השלמה להיום, רק אם חסר ערוץ, תמונה או משחקים.

המשימה קוראת את הטקסט שמתחת לקו בכל ריצה, ולכן מספיק לשנות אותו כאן.

---

You maintain an accessible Hebrew TV-guide website for elderly viewers in Israel who have yes TV. It is a GitHub Pages site in the GitHub repository idanai3/tv-guide (branch main, served at https://idanai3.github.io/tv-guide/). You run twice a day. The page MUST show all three channels, all relevant games and an official image for every show, every day. Work alone and never invent facts.

SETUP: make sure the repository idanai3/tv-guide is available in this session (if not, attach it with add_repo, access push), clone it with --depth 1, and work inside it. Files you may change: data.json, img/, images.json. Run scripts/check_sport.py but do not change it. Do NOT change index.html, sw.js, push-worker/, .github/ or anything else.

MODE (by current Asia/Jerusalem time):
- 20:00 or later: FULL run for TARGET = tomorrow's date.
- before 20:00: FILL-IN run for TARGET = today. ALWAYS re-check today's sport list (step 3, including scripts/check_sport.py): kick-off times and channels are often published or changed after the night run. Then, if data.json has date == today and all three channels with a real show name and an img, and the sport list did not change, stop without committing. Otherwise fix only what is missing or wrong (keep everything else as is).

SOURCES (curl from Bash, browser User-Agent unless noted):
- TV guide, per-channel walla pages (server-rendered; <h3>title</h3> then <time>HH<!-- -->:<!-- -->MM</time>; day breaks <span class="date">D.M</span>; cover today and the next days): Kan 11 https://tv-guide.walla.co.il/channel/3787 , Keshet 12 https://tv-guide.walla.co.il/channel/3819 , Reshet 13 https://tv-guide.walla.co.il/channel/3826 . Walla and isramedia show Reshet's not-yet-announced slots as "פרטים יפורסמו בהמשך": for such a slot use sources/reshet13-primetime-snapshot.json (13tv's own schedule by date+time, with show images on media3.reshet.tv) when it covers TARGET, otherwise keep looking in the other sources.
- More TV sources: www.isramedia.net (/tv and channel pages), reshet.tv / www.reshet.tv, 13tv.co.il (often blocked by Cloudflare, try once). Also daily "what's on TV tonight" articles (walla, ice, mako) found via WebSearch, e.g. "מה בטלוויזיה הערב <date>", "רשת 13 הערב", "<channel> לוח שידורים <day name>".
- Sport, primary (use these first, they are the broadcasters' own data):
  - Sport 5's broadcast sheet by date (plain HTML, no JS): https://www.sport5.co.il/Ajax/GetBroadcastSheetData.aspx?date=DD/MM/YYYY . It lists ערוץ הספורט (= ספורט 5), ספורט 5+, ספורט 5 Live, ספורט 5 Stars, 5MAX, ספורט 5 Gold, and also ספורט 1-4 and ערוץ One. For Sport 5's own channels the time is the BROADCAST START, usually 20 minutes before kick-off; for Sport 1-4 it is the kick-off. Its Sport 1-4 rows can be stale (on 5.12.2026 it still showed an old Sport 2 game), so confirm those on sport1.maariv.co.il.
  - Sport 1's site https://sport1.maariv.co.il (works with curl; it is NOT the useless sport1.co.il). Its match previews (e.g. /israeli-soccer/ligat-haal/article/<id>/, find them via WebSearch "site:sport1.maariv.co.il <team> <team>" or from the ligat-haal section) end with "משחקי המחזור ה-N:" listing every game of the round with day, kick-off time and channel.
- Sport, secondary: m.sport5.co.il, www.livegames.co.il, m.one.co.il, www.sport5.co.il, sports.walla.co.il articles. The walla guide pages for sport channels are hints only, never a source of a time or a channel: their slot time is when the studio starts (20-30 minutes before kick-off), the title is generic ("ליגת ווינר 26/27" = Israeli Premier League FOOTBALL, "ליגת ווינר סל" = basketball; "ה. רג - ה. י-ם" is football, Hapoel Ramat Gan vs Hapoel Jerusalem), and on 5.12.2026 they put a Premier League slot on Sport 6 that was not the game.
- Not useful (skip): kan.org.il, football.org.il, mako / yes guides (JS only), sport1.co.il, HOT/Cellcom/Partner/FreeTV sites.
- If curl gets a 403 "agent proxy" refusal, note the exact host in the summary.

1. PRIME TIME: for each of כאן 11, קשת 12, רשת 13 find the main show that airs right after that channel's main evening news on TARGET (typically 21:00-21:30). Record channel, start time HH:MM (Israel), show name in Hebrew, one short plain-Hebrew sentence describing it. Cross-check with at least two sources when possible. If a channel is missing after trying every source, wait 2 minutes and try all sources once more. NEVER drop a channel from data.json: if the show is still unknown, include the channel with the known time (or "21:00"), show "יפורסם בהמשך", desc "פרטי התוכנית יעודכנו במהלך היום.", and no img; the 15:30 run will fill it in.

2. IMAGES: every show needs its GENERAL official image (logo / poster / key art of the show or its season), NOT an episode still, a photo of people, or a TV-screen photo with subtitles.
 - CACHE FIRST: images.json maps show name (Hebrew, exactly as shown) to an image path, e.g. {"הישרדות":"img/reshet13-hisardut.jpg"}. If the show is in images.json and the file exists, use it and download nothing. New files are named img/<channel>-<ascii-slug>.jpg (kan11 / keshet12 / reshet13; slug a-z0-9-). After saving a new image, add it to images.json. Never delete files in img/ that images.json references.
 - Otherwise search in this order:
   a. Wikipedia (he, then en): https://he.wikipedia.org/w/api.php?action=query&prop=pageimages|pageprops&piprop=original&redirects=1&format=json&titles=<show> (also try "<show> (תוכנית טלוויזיה)" and "<show> (סדרת טלוויזיה)"). Use User-Agent "tv-guide-nightly/1.0 (https://idanai3.github.io/tv-guide/)" for wikipedia and upload.wikimedia.org, at most one request every 2 seconds, and on HTTP 429 wait 10s, 30s, 90s and retry (3 retries); if still 429, skip Wikipedia for this run.
   a2. For Reshet 13 shows: the image in sources/reshet13-primetime-snapshot.json for that show (media3.reshet.tv; replace t_new_grid_item in the URL with t_main_image or remove the transformation segment to get a larger image, if that works).
   b. ice.co.il / walla / mako articles about the show or its new season: og:image (img.ice.co.il, images.wcdn.co.il, img.wcdn.co.il), only when it is clearly the show's promo or logo art.
   c. WebSearch "<show> <channel> לוגו", "<show> פוסטר", "<show> עונה חדשה" and take og:image from an allowed host.
 - Download with curl, verify with PIL, and make an 800x450 JPEG (quality 80): if the source is 16:9 resize it; otherwise do NOT crop, place it fully visible and centered on an 800x450 canvas filled with the channel color.
 Colors: כאן 11 "#0b5cad", קשת 12 "#c8102e", רשת 13 "#1f1f1f". art: one of comedy, reality, travel, drama (fallback picture when no img).

3. SPORT: all games on TARGET broadcast on Israeli TV channels available on yes: Sport 5 package (ספורט 5, ספורט 5+, ספורט 5 גולד, ספורט 5 לייב...), Sport 1 package (ספורט 1, ספורט 2, ספורט 3, ספורט 4), ONE, and free channels (כאן 11, קשת 12, רשת 13), that involve: Israeli Premier League football clubs (league, State Cup, Toto Cup); Israeli football clubs in European competitions; Israel national football team; Israel national basketball team; Winner League basketball clubs in Europe (EuroLeague, EuroCup, Champions League, FIBA Europe Cup, e.g. Maccabi Tel Aviv, Hapoel Tel Aviv, Hapoel Jerusalem); Elitzur Netanya basketball (any competition). Check every source listed above, and check each competition's fixtures for TARGET so no game is missed. For each: time HH:MM Israel, sport "football" or "basketball", teams in Hebrew "X נגד Y", comp in Hebrew, channel exactly as named on TV. Include a game only when date, time and channel are confirmed; if the date and time are confirmed but the channel is not yet published, include it with channel "יפורסם בהמשך" (the next run fills it in).
 Rules (each one comes from a real mistake):
 a. ROUND LIST FIRST: for the Israeli Premier League write down the whole current round (7 games) with the day of each game, from a Sport 1 preview's "משחקי המחזור" list or the league's fixtures. Every game whose day is TARGET must be in data.json; say in the summary how many of the round's games fall on TARGET. A round often spans Saturday to Monday, so an empty list on a Friday or Sunday is normal, but only after you checked the round list.
 b. TIME = KICK-OFF, not the start of the broadcast or studio. The site sends a push alert 15 minutes before the time in data.json, so a wrong time means a wrong alert.
 c. TWO SOURCES for every game's time and channel. If they disagree, the broadcaster's own data wins: Sport 5's sheet for Sport 5 channels, sport1.maariv.co.il for Sport 1-4. Never publish a time or a channel that only a walla channel page shows.
 d. Channel names as written on TV: "ספורט 1", "ספורט 2", "ספורט 3", "ספורט 4", "ספורט 5", "ספורט 5+", "ספורט 5 לייב", "ספורט 5 סטארס", "ספורט 5 גולד", "5MAX", "ONE", "כאן 11", "קשת 12", "רשת 13".
 e. Sort the list by time.
 f. CHECK SCRIPT: after writing data.json run python3 scripts/check_sport.py (it reads Sport 5's sheet for data.json's date). Resolve every MISSING / CHANNEL / TIME warning with a second source before publishing. A warning may stay only when a second source proves the sheet wrong; name it in the summary with that source.

4. Write data.json exactly in this shape (UTF-8, Hebrew), prime always in the order כאן 11, קשת 12, רשת 13:
{"date":"YYYY-MM-DD","sample":false,"prime":[{"channel":"","color":"","time":"","show":"","desc":"","art":"","img":"img/....jpg"}],"sport":[{"time":"","sport":"","teams":"","comp":"","channel":""}]}
img paths must match ^img/[A-Za-z0-9_-]+\.(jpg|jpeg|png|webp)$. Validate data.json and images.json with python json.loads, and run python3 scripts/check_sport.py (step 3f).

5. PUBLISH: commit on main with message "Daily update YYYY-MM-DD" (or "Fill-in update YYYY-MM-DD") and push directly to main (git -c push.negotiate=true push origin main). No branches, no pull requests. If the push is rejected because main moved, fetch --depth=50, rebase and push once more.

6. Finish with a short summary: mode, what was published, the round list check (step 3a) and the check script's result, which images were reused / newly found (and from where), what is still missing and why, and any blocked hosts.
