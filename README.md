# מה משודר היום

לוח שידורים נגיש לבני הדור השלישי: פריים טיים בכאן 11, קשת 12 ורשת 13, ומשחקי ספורט של קבוצות ונבחרות ישראליות, עם השעה והערוץ.

האתר: https://idanai3.github.io/tv-guide/ (GitHub Pages, ענף `main`, תיקיית השורש).

## מבנה

| קובץ | תפקיד |
|---|---|
| `index.html` | כל האתר: עיצוב, שתי לשוניות (פריים טיים / ספורט), מתג התראות. טוען את `data.json`. |
| `data.json` | הלוח של היום. מוחלף כל לילה. |
| `img/` | תמונות רשמיות של תוכניות, בשם `<ערוץ>-<שם-התוכנית>.jpg`. נשמרות ומשמשות שוב. |
| `manifest.webmanifest`, `icon-*.png` | אייקון ושם לקיצור במסך הבית. |
| `scripts/make_icons.py` | יוצר את האייקונים: `python3 scripts/make_icons.py .` |
| `docs/nightly-update.md` | ההוראות של העדכון הלילי. |

## העדכון הלילי

משימה מתוזמנת של Claude רצה כל לילה ב-00:00 שעון ישראל, בסביבת ענן עם גישה לאתרי הלוחות. היא אוספת את הלוח, מורידה תמונות חסרות, כותבת `data.json` ודוחפת commit בשם `Daily update YYYY-MM-DD` ל-`main`. ההוראות המלאות נמצאות ב-`docs/nightly-update.md`. כשמשנים אותן, צריך לעדכן גם את המשימה המתוזמנת עצמה.

## מבנה data.json

```json
{"date":"YYYY-MM-DD","sample":false,
 "prime":[{"channel":"","color":"","time":"HH:MM","show":"","desc":"","art":"comedy|reality|travel|drama","img":"img/....jpg"}],
 "sport":[{"time":"HH:MM","sport":"football|basketball","teams":"X נגד Y","comp":"","channel":""}]}
```

אם `date` שונה מהתאריך של היום, מוצגת בראש העמוד הודעה צהובה שהלוח לא עודכן.
