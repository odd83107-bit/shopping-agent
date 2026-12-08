"""
Ivory - חנות אלקטרוניקה ישראלית
"""
import httpx
import logging
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class IvoryProduct:
    store_id: str = "ivory"
    store_name: str = "Ivory"
    product_id: str = ""
    name: str = ""
    price: float = 0.0
    original_price: float = 0.0
    image_url: str = ""
    product_url: str = ""
    availability: bool = True
    brand: str = ""
    specs: dict = field(default_factory=dict)


class IvoryScraper:
    """
    Ivory - משתמש ב-API הפנימי
    """
    SEARCH_URL = "https://www.ivory.co.il/catalog.php"

    def __init__(self, proxy_url: str = None):
        self.client = httpx.AsyncClient(
            timeout=20.0,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "application/json, text/html",
                "Accept-Language": "he-IL,he;q=0.9",
                "Referer": "https://www.ivory.co.il/",
            },
            proxies={"all://": proxy_url} if proxy_url else None,
        )

    async def search(self, query: str, max_results: int = 20) -> list[IvoryProduct]:
        products = []
        try:
            response = await self.client.get(
                self.SEARCH_URL,
                params={"q": query, "pageSize": max_results}
            )
            if response.status_code == 200:
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(response.text, "lxml")
                for item in soup.select(".product-item, .catalog-item")[:max_results]:
                    name_el = item.select_one(".product-name, h2, h3")
                    price_el = item.select_one(".price, .product-price")
                    link_el = item.select_one("a[href]")
                    img_el = item.select_one("img")

                    if not name_el or not price_el:
                        continue

                    price_text = price_el.get_text(strip=True).replace("₪","").replace(",","").strip()
                    try:
                        price = float("".join(c for c in price_text if c.isdigit() or c == "."))
                    except Exception:
                        price = 0.0

                    href = link_el.get("href","") if link_el else ""
                    if href and not href.startswith("http"):
                        href = f"https://www.ivory.co.il{href}"

                    products.append(IvoryProduct(
                        name=name_el.get_text(strip=True),
                        price=price,
                        original_price=price,
                        image_url=img_el.get("src","") if img_el else "",
                        product_url=href,
                    ))
        except Exception as e:
            logger.error(f"Ivory search error: {e}")
        return products

    async def close(self):
        await self.client.aclose()
