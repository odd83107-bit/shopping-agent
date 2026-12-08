# Supabase Setup — Shopping AI Agent

## שלב 1: צור חשבון

1. לך ל-[supabase.com](https://supabase.com) וצור חשבון חינמי.

## שלב 2: צור פרויקט

1. לחץ **New Project**
2. שם הפרויקט: `shopping-agent`
3. בחר סיסמה חזקה למסד הנתונים
4. בחר Region: **EU West** (הכי קרוב לישראל)
5. לחץ **Create new project** — ממתין ~2 דקות

## שלב 3: הרץ את ה-Schema

1. בתפריט השמאלי לך ל-**SQL Editor**
2. לחץ **New query**
3. העתק את תוכן `supabase/schema.sql` והדבק
4. לחץ **Run** (Ctrl+Enter)
5. חזור על זה עם תוכן `supabase/seed.sql`

## שלב 4: העתק את המפתחות

1. לך ל-**Project Settings → API**
2. העתק:
   - **Project URL** → `SUPABASE_URL`
   - **anon public** key → `SUPABASE_ANON_KEY`
   - **service_role** key → `SUPABASE_SERVICE_KEY`

## שלב 5: הוסף ל-.env

```env
SUPABASE_URL=https://xxxxxxxxxxxx.supabase.co
SUPABASE_ANON_KEY=eyJ...
SUPABASE_SERVICE_KEY=eyJ...
```

## מבנה הטבלאות

| טבלה | תיאור |
|------|-------|
| `stores` | חנויות (KSP, שופרסל וכו') |
| `products` | מוצרים עם ברקוד וקטגוריה |
| `prices` | מחירים per חנות + זמן scraping |
| `users` | משתמשי WhatsApp |
| `searches` | היסטוריית חיפושים |

## שימוש בקוד

```python
from app.database.supabase_client import save_price, get_cached_prices, save_search, get_user

# שמור מחיר
await save_price(product_id, store_id, 299.90, url="https://...")

# קבל מחירים ממוצרים (מקסימום שעה ישן)
prices = await get_cached_prices(product_id, max_age_minutes=60)

# שמור חיפוש
await save_search(phone="+972501234567", query="אייפון 15", results_count=5)

# קבל משתמש
user = await get_user(phone="+972501234567")
```
