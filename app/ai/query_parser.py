"""
AI Engine לפרסור שאילתות קנייה בעברית.
משתמש ב-Gemini Flash - חינם! מיליון הודעות בחודש.
"""
import json
import httpx
import logging
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)

GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent"


@dataclass
class ParsedQuery:
    product_type: str
    search_terms: list[str]
    max_price: Optional[float]
    min_price: Optional[float]
    brand: Optional[str]
    features: list[str]
    category: str               # "electronics", "food", "clothing", "general"
    urgency: str                # "fast", "normal", "flexible"
    quantity: int = 1


SYSTEM_PROMPT = """אתה מנוע חיפוש קניות ישראלי חכם.
המשתמש שולח בקשת קנייה בעברית, ואתה מחלץ מידע מובנה.
החזר JSON בלבד ללא הסברים ללא markdown:
{"product_type":"שם המוצר","search_terms":["מילות","חיפוש"],"max_price":null,"min_price":null,"brand":null,"features":[],"category":"electronics","urgency":"normal","quantity":1}
category יכול להיות: electronics, food, clothing, appliances, general
דוגמאות:
מקרר שקט לדירה קטנה עד 3000 שקל → category: appliances, max_price: 3000, features: [שקט]
חלב 3% תנובה → category: food, brand: תנובה
אייפון 15 → category: electronics, brand: Apple
"""


class QueryParser:
    def __init__(self, gemini_api_key: str):
        self.api_key = gemini_api_key
        self.client = httpx.AsyncClient(timeout=15.0)

    async def parse(self, user_message: str) -> ParsedQuery:
        """פרסור שאילתה עם Gemini Flash - חינם!"""
        try:
            response = await self.client.post(
                f"{GEMINI_API_URL}?key={self.api_key}",
                json={
                    "contents": [{
                        "parts": [{
                            "text": f"{SYSTEM_PROMPT}\n\nשאילתה: {user_message}"
                        }]
                    }],
                    "generationConfig": {
                        "temperature": 0.1,
                        "maxOutputTokens": 500,
                    }
                }
            )

            text = response.json()["candidates"][0]["content"]["parts"][0]["text"].strip()

            # נקה אם יש markdown
            if "```" in text:
                text = text.split("```")[1]
                if text.startswith("json"):
                    text = text[4:]
                text = text.strip()

            data = json.loads(text)

            return ParsedQuery(
                product_type=data.get("product_type", user_message),
                search_terms=data.get("search_terms", [user_message]),
                max_price=data.get("max_price"),
                min_price=data.get("min_price"),
                brand=data.get("brand"),
                features=data.get("features", []),
                category=data.get("category", "general"),
                urgency=data.get("urgency", "normal"),
                quantity=data.get("quantity", 1),
            )

        except Exception as e:
            logger.error(f"Query parse error: {e}")
            return ParsedQuery(
                product_type=user_message,
                search_terms=[user_message],
                max_price=None,
                min_price=None,
                brand=None,
                features=[],
                category="general",
                urgency="normal",
            )

    async def format_recommendation(self, products: list[dict], query: ParsedQuery) -> str:
        """המלצה חכמה מהתוצאות - גם עם Gemini חינם"""
        if not products:
            return f"לא מצאתי מוצרים עבור: {query.product_type}"

        products_text = "\n".join([
            f"{i+1}. {p['name']} - ₪{p['price']:.0f} ב{p['store']}"
            for i, p in enumerate(products[:5])
        ])

        prompt = f"""המשתמש חיפש: "{query.product_type}"
תכונות רצויות: {', '.join(query.features) if query.features else 'ללא'}
תקציב: {f'עד ₪{query.max_price:.0f}' if query.max_price else 'לא הוגדר'}

תוצאות:
{products_text}

כתוב המלצה קצרה ב-2 משפטים בעברית:
1. איזה מוצר לקנות ולמה
2. למה זה הכי כדאי"""

        try:
            response = await self.client.post(
                f"{GEMINI_API_URL}?key={self.api_key}",
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.3, "maxOutputTokens": 200}
                }
            )
            return response.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
        except Exception:
            best = products[0]
            return f"הכי מומלץ: {best['name']} ב-₪{best['price']:.0f} מ{best['store']}."

    async def close(self):
        await self.client.aclose()
