"""
בדיקה מהירה - האם Gemini עובד?
הרץ: python test_gemini.py
"""
import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app.ai.query_parser import QueryParser

GEMINI_KEY = input("הכנס את מפתח Gemini שלך: ").strip()

async def test():
    parser = QueryParser(gemini_api_key=GEMINI_KEY)

    queries = [
        "מקרר שקט לדירה קטנה עד 3000 שקל",
        "חלב 3% תנובה",
        "אייפון 15 פרו",
    ]

    print("\n🧪 בודק Gemini Flash...\n")

    for q in queries:
        result = await parser.parse(q)
        print(f"שאילתה: '{q}'")
        print(f"  → סוג מוצר: {result.product_type}")
        print(f"  → קטגוריה: {result.category}")
        print(f"  → תקציב מקסימלי: {result.max_price}")
        print(f"  → תכונות: {result.features}")
        print()

    await parser.close()
    print("✅ Gemini עובד מצוין!")

asyncio.run(test())
