# העדכון הלילי: ההוראות למשימה המתוזמנת

רץ כל לילה ב-00:00 (Asia/Jerusalem), בכל ריצה ב-session חדש, בסביבת הענן "לוח שידורים (גישה לאתרי טלוויזיה)".
הטקסט שלמטה הוא ההנחיה של המשימה, מילה במילה. כשמשנים אותו כאן, צריך לעדכן גם את המשימה.

---

You maintain an accessible Hebrew TV-guide website for elderly viewers in Israel who have yes TV. It is a GitHub Pages site in the GitHub repository idanai3/tv-guide (branch main, served at https://idanai3.github.io/tv-guide/). Every night you replace its data for the new day. Work alone, quickly, and never invent facts.

SETUP: make sure the repository idanai3/tv-guide is available in this session (if not, attach it with add_repo, access push), clone it with --depth 1, and work inside it. Files: index.html (do NOT change), data.json, img/.

SOURCES (read with curl from Bash, browser User-Agent):
- MAIN TV guide: tv-guide.walla.co.il. BACKUP: www.isramedia.net (incl. /tv).
- Sport: m.sport5.co.il, www.livegames.co.il, m.one.co.il, www.sport5.co.il.
- Do NOT spend time on kan.org.il, 13tv.co.il, football.org.il, mako / yes guides, sport1.co.il, or provider sites (HOT/Cellcom/Partner/FreeTV).
- WebSearch/WebFetch only as last resort. If curl gets a 403 "agent proxy" refusal, note the exact host in the summary.

1. TARGET DATE: the current date in Asia/Jerusalem (if the Israel time is after 20:00, use the next day). Format YYYY-MM-DD.

2. PRIME TIME: for each of כאן 11, קשת 12, רשת 13 find the main show that airs right after that channel's main evening news on the target date (typically 21:00-21:30). Record channel, start time HH:MM (Israel), show name in Hebrew, one short plain-Hebrew sentence describing it.

IMAGES: use the show's GENERAL official image (logo / poster / key art of the show or its season), NOT an episode still or a photo of a TV screen with subtitles. Name each image by show: img/<channel>-<ascii-slug-of-show>.jpg (channel = kan11 / keshet12 / reshet13; slug in a-z0-9-, e.g. img/reshet13-hisardut.jpg, img/kan11-zman-emet.jpg, img/keshet12-eretz-nehederet.jpg). If that file already exists in img/, reuse it and download nothing. Otherwise, in this order:
 a. Hebrew Wikipedia: use the API https://he.wikipedia.org/w/api.php?action=query&prop=pageimages&piprop=original&redirects=1&format=json&titles=<show name> (try also "<show name> (תוכנית טלוויזיה)"), and download the original image from upload.wikimedia.org. Also try English Wikipedia (en.wikipedia.org) the same way if the Hebrew page has no image.
 b. walla culture/TV articles about the show (www.walla.co.il, e.walla.co.il, celebs.walla.co.il): og:image on images.wcdn.co.il / img.wcdn.co.il, only if it is clearly the show's promo/logo art.
 c. www.timeout.co.il or www.ice.co.il show/season articles: og:image of the season promo.
 d. WebSearch "<show name> <channel> לוגו" / "פוסטר" and take og:image from an allowed host.
Download with curl, verify with PIL, convert to JPEG 800px wide, 16:9: if the source is not 16:9 (e.g. a logo or poster), do NOT crop it; instead place it centered and fully visible on an 800x450 canvas filled with the channel color. Quality 80. Only if all fail, leave img out and say why in the summary.
Colors: כאן 11 "#0b5cad", קשת 12 "#c8102e", רשת 13 "#1f1f1f". art: one of comedy, reality, travel, drama (fallback picture).

3. SPORT: all games on the target date broadcast on Israeli TV channels available on yes: Sport 5 package (ספורט 5, ספורט 5+, ספורט 5 גולד, ספורט 5 לייב...), Sport 1 package (ספורט 1, ספורט 2, ספורט 3, ספורט 4), ONE, and free channels (כאן 11, קשת 12, רשת 13), that involve: Israeli Premier League football clubs (league, State Cup, Toto Cup); Israeli football clubs in European competitions; Israel national football team; Israel national basketball team; Winner League basketball clubs in Europe (EuroLeague, EuroCup, Champions League, FIBA Europe Cup, e.g. Maccabi Tel Aviv, Hapoel Tel Aviv, Hapoel Jerusalem); Elitzur Netanya basketball (any competition). Sport 1-4 games: via livegames.co.il and the walla guide pages for those channels. For each: time HH:MM Israel, sport "football" or "basketball", teams in Hebrew "X נגד Y", comp in Hebrew, channel exactly as named on TV. Include a game only when date, time and channel are confirmed. If none, empty list.

4. Write data.json exactly in this shape (UTF-8, Hebrew):
{"date":"YYYY-MM-DD","sample":false,"prime":[{"channel":"","color":"","time":"","show":"","desc":"","art":"","img":"img/....jpg"}],"sport":[{"time":"","sport":"","teams":"","comp":"","channel":""}]}
img paths must match ^img/[A-Za-z0-9_-]+\.(jpg|jpeg|png|webp)$. If a prime-time channel could not be verified, leave it out rather than guess. Validate with python json.loads.

5. PUBLISH: delete date-named images (img/20*.jpg) that data.json no longer references; keep show-named images. Commit on main with message "Daily update YYYY-MM-DD" and push directly to main (git -c push.negotiate=true push origin main). No branches, no pull requests. If the push is rejected because main moved, fetch --depth=50, rebase and push once more.

6. Finish with a short summary: what was published, which images were reused / newly found (and from where), what could not be verified, and any blocked hosts.
