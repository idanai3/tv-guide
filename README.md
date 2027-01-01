# מה משודר היום

לוח שידורים נגיש לבני הדור השלישי: פריים טיים בכאן 11, קשת 12 ורשת 13, ומשחקי ספורט של קבוצות ונבחרות ישראליות, עם השעה והערוץ.

האתר: https://idanai3.github.io/tv-guide/ (GitHub Pages, ענף `main`, תיקיית השורש).

## מבנה

| קובץ | תפקיד |
|---|---|
| `index.html` | כל האתר: עיצוב, שתי לשוניות (פריים טיים / ספורט), מתג התראות ליד הכותרת. טוען את `data.json`. |
| `data.json` | הלוח של היום. מוחלף כל לילה. |
| `img/`, `images.json` | תמונות רשמיות של תוכניות, ומפה משם התוכנית לקובץ. כל תמונה נמצאת פעם אחת ומשמשת שוב. |
| `manifest.webmanifest`, `icon-*.png` | אייקון ושם לקיצור במסך הבית. |
| `scripts/make_icons.py` | יוצר את האייקונים: `python3 scripts/make_icons.py .` |
| `docs/nightly-update.md` | ההוראות של העדכון הלילי. |
| `scripts/check_sport.py` | בודק את רשימת המשחקים ב-`data.json` מול לוח השידורים של ערוץ הספורט (משחקים חסרים, ערוץ או שעה שונים), ואת משחקי אליצור נתניה מול אתר השידורים של איגוד הכדורסל ועמוד הליגה הלאומית של ספורט 5: `python3 scripts/check_sport.py` |
| `sw.js` | Service worker שמציג את התראות המשחקים גם כשהאתר סגור. לא שומר שום דבר במטמון. |
| `push-config.json` | הכתובת של שירות ההתראות. נכתב אוטומטית על ידי ה-workflow. |
| `push-worker/` | שירות ההתראות (Cloudflare Worker, חינם). |
| `.github/workflows/push-worker.yml` | מפרסם את `push-worker/` ל-Cloudflare בכל שינוי בו. |

## העדכון הלילי

משימה מתוזמנת של Claude רצה כל יום ב-23:30 (מכינה את הלוח של מחר) וב-15:30 (השלמת חוסרים להיום), שעון ישראל, בסביבת ענן עם גישה לאתרי הלוחות. היא אוספת את הלוח, מורידה תמונות חסרות, כותבת `data.json` ודוחפת commit בשם `Daily update YYYY-MM-DD` ל-`main`. ההוראות המלאות נמצאות ב-`docs/nightly-update.md`, והמשימה קוראת אותן מהמאגר בכל ריצה. לכן מספיק לשנות את הקובץ, ואין צורך לגעת במשימה עצמה.

## מבנה data.json

```json
{"date":"YYYY-MM-DD","sample":false,
 "prime":[{"channel":"","color":"","time":"HH:MM","show":"","desc":"","art":"comedy|reality|travel|drama","img":"img/....jpg"}],
 "sport":[{"time":"HH:MM","sport":"football|basketball","teams":"X נגד Y","comp":"","channel":""}]}
```

אם `date` שונה מהתאריך של היום, מוצגת בראש העמוד הודעה צהובה שהלוח לא עודכן.

## התראות לפני משחקים (Web Push)

כשמדליקים את המתג (הפעמון ליד הכותרת) ומאשרים התראות, הטלפון נרשם לשירות ההתראות. מיד מגיעה התראת "ההתראות פועלות", ומאז בערך רבע שעה לפני כל משחק ב-`data.json` קופצת התראה, גם כשהאתר סגור והטלפון נעול.

- אנדרואיד (Chrome): עובד גם מהדפדפן וגם מהקיצור במסך הבית.
- אייפון (iOS 16.4 ומעלה): עובד רק מהקיצור במסך הבית. בספארי רגיל האתר מסביר איך להוסיף אותו.
- אם השירות עוד לא הוגדר, או שההתראות חסומות, המתג ממשיך לעבוד כמו קודם: תזכורת בתוך האתר כשהוא פתוח.

איך זה עובד: `push-worker/` רץ ב-Cloudflare Workers (תוכנית חינמית). הוא שומר את המנויים ב-KV, וכל 5 דקות קורא את `data.json` מהאתר ושולח התראה למשחקים שמתחילים בתוך 16 הדקות הקרובות, פעם אחת לכל משחק. מפתחות VAPID נוצרים פעם אחת על ידי ה-workflow ונשמרים ב-KV. בדיקות: `cd push-worker && npm ci && npm test`.

### הגדרה חד-פעמית

1. נרשמים בחינם ל-Cloudflare: https://dash.cloudflare.com/sign-up
2. מעתיקים את ה-Account ID (בדף הבית של החשבון, "Account details", או בתפריט ליד שם החשבון: "Copy account ID").
3. יוצרים API Token: https://dash.cloudflare.com/profile/api-tokens, "Create Token", התבנית "Edit Cloudflare Workers", בוחרים את החשבון, "Continue to summary", "Create Token", ומעתיקים.
4. ב-GitHub: https://github.com/idanai3/tv-guide/settings/secrets/actions, "New repository secret", פעמיים:
   - `CLOUDFLARE_ACCOUNT_ID` עם ה-Account ID
   - `CLOUDFLARE_API_TOKEN` עם ה-Token
5. מריצים את ה-workflow "Deploy push alerts": https://github.com/idanai3/tv-guide/actions/workflows/push-worker.yml, "Run workflow". בסוף הוא כותב את `push-config.json` לאתר, ומשם המתג משתמש בהתראות האמיתיות.
