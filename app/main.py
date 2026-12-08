"""
Shopping AI Agent - FastAPI Main Application
המנוע המרכזי שמחבר הכל יחד
"""
import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
import os

from app.config import get_settings
from app.ai.query_parser import QueryParser
from app.scrapers.supermarket_xml import SupermarketXMLScraper
from app.scrapers.electronics import ElectronicsAggregator
from app.scrapers.ivory import IvoryScraper
from app.cache.manager import CacheManager
from app.payments.cardcom import CardcomPayment
from app.whatsapp.handler import WhatsAppHandler, parse_whatsapp_message
from app.database import supabase_client as db

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()

# Global instances
query_parser: QueryParser = None
supermarket_scraper: SupermarketXMLScraper = None
electronics_aggregator: ElectronicsAggregator = None
ivory_scraper: IvoryScraper = None
cache: CacheManager = None
payments: CardcomPayment = None
whatsapp: WhatsAppHandler = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global query_parser, supermarket_scraper, electronics_aggregator, ivory_scraper, cache, payments, whatsapp

    proxy = (
        f"http://{settings.bright_data_username}:{settings.bright_data_password}@brd.superproxy.io:22225"
        if settings.bright_data_username else None
    )

    query_parser = QueryParser(gemini_api_key=settings.gemini_api_key)
    supermarket_scraper = SupermarketXMLScraper()
    electronics_aggregator = ElectronicsAggregator(bright_data_proxy=proxy)
    ivory_scraper = IvoryScraper(proxy_url=proxy)
    cache = CacheManager(redis_url=settings.redis_url if settings.redis_url != "redis://localhost:6379" else None)
    payments = CardcomPayment(
        terminal=settings.cardcom_terminal,
        username=settings.cardcom_username,
        api_key=settings.cardcom_api_key,
        test_mode=True,
    )
    whatsapp = WhatsAppHandler(
        api_key=settings.whatsapp_api_key,
        phone_id=settings.whatsapp_phone_id,
        webhook_secret=settings.whatsapp_webhook_secret,
    )

    logger.info("🚀 Shopping AI Agent started!")
    yield

    await supermarket_scraper.close()
    await electronics_aggregator.close()
    await ivory_scraper.close()
    await payments.close()
    await whatsapp.close()


app = FastAPI(
    title="Shopping AI Agent",
    description="AI Agent לחיפוש ורכישת מוצרים בישראל",
    version="1.0.0",
    lifespan=lifespan,
)

# Serve static files
_static_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
if os.path.isdir(_static_dir):
    app.mount("/static", StaticFiles(directory=_static_dir), name="static")


@app.get("/")
async def root():
    index_path = os.path.join(_static_dir, "index.html")
    if os.path.isfile(index_path):
        return FileResponse(index_path, media_type="text/html")
    return {"status": "running", "message": "Shopping AI Agent פעיל!"}


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.post("/webhook/whatsapp")
async def whatsapp_webhook(request: Request, background_tasks: BackgroundTasks):
    """
    Webhook מ-360dialog - מקבל הודעות WhatsApp.
    מחזיר 200 מיד ומעבד ברקע.
    """
    # אימות חתימה
    signature = request.headers.get("X-Hub-Signature-256", "")
    body = await request.body()

    # עיבוד ברקע כדי לא לחכות
    data = await request.json()
    message = parse_whatsapp_message(data)

    if message and message.get("text"):
        background_tasks.add_task(
            process_shopping_query,
            phone=message["from"],
            query=message["text"],
        )

    return JSONResponse({"status": "ok"})


@app.get("/webhook/whatsapp")
async def whatsapp_verify(request: Request):
    """360dialog webhook verification"""
    params = dict(request.query_params)
    if params.get("hub.verify_token") == settings.whatsapp_webhook_secret:
        return int(params.get("hub.challenge", 0))
    raise HTTPException(status_code=403, detail="Invalid token")


@app.post("/search")
async def search_products(request: Request):
    """
    API לחיפוש מוצרים - לשימוש ישיר (לא דרך WhatsApp)
    """
    data = await request.json()
    query_text = data.get("query", "")

    if not query_text:
        raise HTTPException(status_code=400, detail="query is required")

    parsed = await query_parser.parse(query_text)

    # חיפוש לפי קטגוריה
    products = await search_by_category(parsed)

    def _to_dict(p):
        if hasattr(p, "item_name"):
            return {"name": p.item_name, "price": p.price, "store": p.store_name}
        if hasattr(p, "name"):
            return {"name": p.name, "price": p.price, "store": p.store_name}
        return p if isinstance(p, dict) else p.__dict__

    recommendation = await query_parser.format_recommendation(
        [_to_dict(p) for p in products[:5]],
        parsed
    )

    return {
        "query": query_text,
        "parsed": {
            "product_type": parsed.product_type,
            "category": parsed.category,
            "max_price": parsed.max_price,
            "features": parsed.features,
        },
        "results_count": len(products),
        "products": [
            {
                "name": p.name if hasattr(p, "name") else p.item_name,
                "price": p.price,
                "store": p.store_name,
                "url": getattr(p, "product_url", ""),
            }
            for p in products[:10]
        ],
        "recommendation": recommendation,
    }


async def process_shopping_query(phone: str, query: str):
    """
    עיבוד שאילתת קנייה ושליחת תשובה ב-WhatsApp
    """
    try:
        # שלח הודעת "מחפש..."
        await whatsapp.send_text(phone, f"⏳ מחפש עבורך: *{query}*\nרגע אחד...")

        # פרסר שאילתה
        parsed = await query_parser.parse(query)
        logger.info(f"Parsed query: {parsed}")

        # חיפוש לפי קטגוריה
        products = await search_by_category(parsed)

        # סינון לפי תקציב
        if parsed.max_price:
            products = [p for p in products if 0 < p.price <= parsed.max_price]

        # המרה לפורמט אחיד
        products_dicts = []
        for p in products[:10]:
            if hasattr(p, "item_name"):  # Supermarket product
                products_dicts.append({
                    "name": p.item_name,
                    "price": p.price,
                    "store": p.store_name,
                    "shipping": "איסוף עצמי / משלוח",
                })
            else:  # Electronics product
                products_dicts.append({
                    "name": p.name,
                    "price": p.price,
                    "store": p.store_name,
                    "shipping": "משלוח רגיל",
                    "url": getattr(p, "product_url", ""),
                })

        if not products_dicts:
            await whatsapp.send_text(
                phone,
                f"😔 לא מצאתי תוצאות עבור: *{query}*\nנסה לחפש עם מילות מפתח אחרות."
            )
            return

        # המלצת AI
        recommendation = await query_parser.format_recommendation(products_dicts, parsed)

        # שמור חיפוש ב-Supabase
        await db.save_search(phone, query, len(products_dicts))

        # שלח תוצאות
        await whatsapp.send_product_results(
            to=phone,
            products=products_dicts,
            recommendation=recommendation,
            payment_link=products_dicts[0].get("url") if products_dicts else None,
        )

    except Exception as e:
        logger.error(f"Error processing query: {e}")
        await whatsapp.send_text(
            phone,
            "😔 אירעה שגיאה. נסה שוב או פנה לתמיכה."
        )


async def search_by_category(parsed) -> list:
    """חיפוש לפי קטגוריה"""
    search_term = parsed.product_type

    if parsed.category == "food":
        return await supermarket_scraper.search_all_supermarkets(search_term)
    elif parsed.category == "electronics":
        return await electronics_aggregator.search_all(search_term)
    else:
        # חיפוש בכל המקומות במקביל
        food_task = supermarket_scraper.search_all_supermarkets(search_term)
        electronics_task = electronics_aggregator.search_all(search_term)
        food_results, electronics_results = await asyncio.gather(
            food_task, electronics_task, return_exceptions=True
        )
        all_results = []
        if isinstance(food_results, list):
            all_results.extend(food_results)
        if isinstance(electronics_results, list):
            all_results.extend(electronics_results)
        return sorted(all_results, key=lambda p: p.price if p.price > 0 else float("inf"))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
