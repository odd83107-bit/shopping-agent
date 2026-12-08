"""
בדיקה מלאה של המערכת
הרץ: python test_full.py
"""
import asyncio
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))

# קרא מפתח מה-.env
from dotenv import load_dotenv
load_dotenv()

GEMINI_KEY = os.getenv("GEMINI_API_KEY", "")

if not GEMINI_KEY or "תכניס" in GEMINI_KEY:
    print("❌ חסר מפתח Gemini!")
    print("   פתח את קובץ .env ושנה את שורת GEMINI_API_KEY")
    sys.exit(1)


async def test_ai():
    from app.ai.query_parser import QueryParser
    parser = QueryParser(gemini_api_key=GEMINI_KEY)

    print("🧠 בודק AI (Gemini Flash)...")
    result = await parser.parse("מקרר שקט לדירה קטנה עד 3000 שקל")
    print(f"   ✅ מוצר: {result.product_type}")
    print(f"   ✅ קטגוריה: {result.category}")
    print(f"   ✅ תקציב: ₪{result.max_price}")
    print(f"   ✅ תכונות: {result.features}")
    await parser.close()


async def test_cache():
    from app.cache.manager import CacheManager
    cache = CacheManager()
    print("\n💾 בודק Cache...")
    cache.set_prices("test", "מקרר", [{"name": "מקרר טסט", "price": 1000}], ttl=60)
    result = cache.get_prices("test", "מקרר")
    print(f"   ✅ Cache עובד: {result[0]['name']}")
    print(f"   ✅ סטטוס: {cache.stats()}")


async def test_supermarket():
    from app.scrapers.supermarket_xml import SupermarketXMLScraper
    scraper = SupermarketXMLScraper()
    print("\n🛒 בודק XML שופרסל (חינם)...")
    try:
        products = await scraper.fetch_shufersal_prices("חלב")
        if products:
            print(f"   ✅ נמצאו {len(products)} מוצרים")
            print(f"   ✅ דוגמה: {products[0].item_name} - ₪{products[0].price}")
        else:
            print("   ⚠️ לא נמצאו מוצרים (ייתכן שהURL השתנה)")
    except Exception as e:
        print(f"   ⚠️ שגיאה: {e}")
    await scraper.close()


async def main():
    print("=" * 50)
    print("   Shopping AI Agent - בדיקה מלאה")
    print("=" * 50)

    await test_ai()
    await test_cache()
    await test_supermarket()

    print("\n" + "=" * 50)
    print("✅ המערכת מוכנה!")
    print("\nלהפעלה מלאה:")
    print("   start.bat")
    print("\nואז בדוק ב:")
    print("   http://localhost:8000")
    print("=" * 50)


asyncio.run(main())
