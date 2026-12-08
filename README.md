# Shopping AI Agent 🛒

AI Agent לחיפוש ורכישת מוצרים בישראל דרך WhatsApp.

## מה זה עושה?
- מחפש מחירים מ-30+ חנויות ישראליות במקביל
- עונה דרך WhatsApp תוך שניות
- ממליץ על הכי טוב לפי מחיר, משלוח ואיכות
- תשלום מובנה דרך Cardcom

## הפעלה מהירה

### 1. התקן dependencies
```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. הגדר .env
```bash
cp .env.example .env
# ערוך את הקובץ עם המפתחות שלך
```

### 3. הרץ
```bash
uvicorn app.main:app --reload
```

## ארכיטקטורה

```
WhatsApp (360dialog) → FastAPI → Claude Haiku (AI)
                                      ↓
                      Supermarket XML (Free!) 
                      + KSP/Zap Scrapers
                                      ↓
                              תוצאות + המלצה
                                      ↓
                      WhatsApp → Cardcom (תשלום)
```

## חנויות מחוברות
- ✅ שופרסל (XML ממשלתי חינם)
- ✅ רמי לוי (XML ממשלתי חינם)
- ✅ זאפ (השוואת מחירים - KSP, Ivory, Bug ועוד)
- ✅ KSP (API פנימי)
- 🔜 Ivory, Bug, Amazon IL

## עלויות חודשיות MVP
| שירות | עלות |
|---|---|
| Railway | $20 |
| Bright Data | $50-100 |
| 360dialog WhatsApp | €49 |
| Claude Haiku API | $10-30 |
| **סה"כ** | **~$150-200/חודש** |
