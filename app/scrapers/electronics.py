"""
Scraper לחנויות אלקטרוניקה ישראליות: KSP, Ivory, Bug, זאפ
משתמש ב-Playwright עם Bright Data proxies לעקוף חסימות.
"""
import asyncio
import httpx
import json
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class ElectronicsProduct:
    store_id: str
    store_name: str
    product_id: str
    name: str
    price: float
    original_price: float
    image_url: str
    product_url: str
    availability: bool
    rating: float = 0.0
    reviews_count: int = 0
    brand: str = ""
    model: str = ""
    specs: dict = None

    def __post_init__(self):
        if self.specs is None:
            self.specs = {}


class ZapScraper:
    """
    זאפ - אתר השוואת מחירים ישראלי.
    מחזיר מחירים מ-KSP, Ivory, Bug ועוד בבת אחת!
    """

    BASE_URL = "https://www.zap.co.il"
    SEARCH_API = "https://www.zap.co.il/searchapi.aspx"

    def __init__(self, proxy_url: str = None):
        self.proxy_url = proxy_url
        self.client = httpx.AsyncClient(
            timeout=20.0,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "application/json, text/html",
                "Accept-Language": "he-IL,he;q=0.9,en;q=0.8",
                "Referer": "https://www.zap.co.il/",
            },
            proxies={"all://": proxy_url} if proxy_url else None,
        )

    async def search(self, query: str, max_results: int = 20) -> list[ElectronicsProduct]:
        """חיפוש מוצרים בזאפ"""
        products = []
        try:
            params = {
                "keyword": query,
                "pageSize": max_results,
                "pageIndex": 1,
            }
            response = await self.client.get(self.SEARCH_API, params=params)

            if response.status_code == 200:
                # זאפ מחזיר HTML - נפרסר
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(response.text, "lxml")

                for item in soup.select(".ProductBox"):
                    try:
                        name_el = item.select_one(".ProductName")
                        price_el = item.select_one(".PriceField")
                        link_el = item.select_one("a[href]")
                        img_el = item.select_one("img")

                        if not name_el or not price_el:
                            continue

                        price_text = price_el.get_text(strip=True).replace("₪", "").replace(",", "").strip()
                        price = float(price_text) if price_text.replace(".", "").isdigit() else 0.0

                        products.append(ElectronicsProduct(
                            store_id="zap",
                            store_name="זאפ",
                            product_id=link_el["href"].split("=")[-1] if link_el else "",
                            name=name_el.get_text(strip=True),
                            price=price,
                            original_price=price,
                            image_url=img_el.get("src", "") if img_el else "",
                            product_url=f"{self.BASE_URL}{link_el['href']}" if link_el else "",
                            availability=True,
                        ))
                    except Exception:
                        continue

        except Exception as e:
            logger.error(f"Zap search error: {e}")

        return products

    async def get_price_comparison(self, zap_product_id: str) -> list[dict]:
        """
        מביא השוואת מחירים לפי ID מוצר בזאפ.
        מחזיר מחירים מכל החנויות שמוכרות את המוצר.
        """
        prices = []
        try:
            url = f"{self.BASE_URL}/Prices.aspx?sog={zap_product_id}"
            response = await self.client.get(url)

            if response.status_code == 200:
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(response.text, "lxml")

                for row in soup.select(".PriceRow, .store-row"):
                    store_el = row.select_one(".StoreName, .store-name")
                    price_el = row.select_one(".Price, .price")
                    shipping_el = row.select_one(".Shipping, .shipping")

                    if store_el and price_el:
                        price_text = price_el.get_text(strip=True).replace("₪", "").replace(",", "").strip()
                        prices.append({
                            "store": store_el.get_text(strip=True),
                            "price": float(price_text) if price_text.replace(".", "").isdigit() else 0.0,
                            "shipping": shipping_el.get_text(strip=True) if shipping_el else "לא ידוע",
                        })

            # מיון לפי מחיר
            prices.sort(key=lambda x: x["price"])
        except Exception as e:
            logger.error(f"Zap price comparison error: {e}")

        return prices

    async def close(self):
        await self.client.aclose()


class KSPScraper:
    """
    KSP - חנות אלקטרוניקה ישראלית.
    משתמש ב-API הפנימי של KSP.
    """

    API_URL = "https://ksp.co.il/actions/searchProductList.php"

    def __init__(self, proxy_url: str = None):
        self.client = httpx.AsyncClient(
            timeout=20.0,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "application/json",
                "Referer": "https://ksp.co.il/",
                "X-Requested-With": "XMLHttpRequest",
            },
            proxies={"all://": proxy_url} if proxy_url else None,
        )

    async def search(self, query: str, max_results: int = 20) -> list[ElectronicsProduct]:
        products = []
        try:
            params = {
                "q": query,
                "pn": 1,
                "rn": max_results,
            }
            response = await self.client.get(self.API_URL, params=params)

            if response.status_code == 200:
                data = response.json()
                items = data.get("result", {}).get("items", [])

                for item in items:
                    price = float(item.get("price", 0))
                    products.append(ElectronicsProduct(
                        store_id="ksp",
                        store_name="KSP",
                        product_id=str(item.get("id", "")),
                        name=item.get("name", ""),
                        price=price,
                        original_price=float(item.get("old_price", price)),
                        image_url=item.get("img", ""),
                        product_url=f"https://ksp.co.il/web/item/{item.get('id', '')}",
                        availability=item.get("isAvailable", True),
                        brand=item.get("brand", ""),
                        model=item.get("model", ""),
                    ))
        except Exception as e:
            logger.error(f"KSP search error: {e}")

        return products

    async def close(self):
        await self.client.aclose()


class ElectronicsAggregator:
    """
    מאגד חיפושים מכל חנויות האלקטרוניקה במקביל.
    """

    def __init__(self, bright_data_proxy: str = None):
        self.zap = ZapScraper(proxy_url=bright_data_proxy)
        self.ksp = KSPScraper(proxy_url=bright_data_proxy)

    async def search_all(self, query: str) -> list[ElectronicsProduct]:
        """חיפוש במקביל בכל החנויות"""
        tasks = [
            self.zap.search(query),
            self.ksp.search(query),
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        all_products = []
        for result in results:
            if isinstance(result, list):
                all_products.extend(result)

        # מיון לפי מחיר
        all_products.sort(key=lambda p: p.price if p.price > 0 else float("inf"))
        return all_products

    async def close(self):
        await self.zap.close()
        await self.ksp.close()
