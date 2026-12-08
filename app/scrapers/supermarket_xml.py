"""
Israeli supermarket price scraper using government-mandated XML files.
All large chains are LEGALLY REQUIRED to publish prices publicly.
Shufersal: index page → Azure Blob gz files → XML inside
Rami Levy: direct XML endpoint
"""
import asyncio
import gzip
import io
import re
import httpx
from dataclasses import dataclass
from xml.etree import ElementTree as ET
import logging

logger = logging.getLogger(__name__)

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}


@dataclass
class Product:
    store_id: str
    store_name: str
    item_code: str
    item_name: str
    manufacturer_name: str
    manufacture_country: str
    manufacturer_item_description: str
    unit_qty: str
    quantity: float
    unit_of_measure: str
    is_weighted: bool
    quantity_in_package: float
    price: float
    unit_of_measure_price: float
    allow_discount: bool
    item_status: int
    category: str = ""


def _get_text(element, tag: str) -> str:
    child = element.find(tag)
    return child.text.strip() if child is not None and child.text else ""


def _parse_xml_products(xml_bytes: bytes, store_id: str, store_name: str,
                         search_term: str) -> list[Product]:
    products = []
    try:
        root = ET.fromstring(xml_bytes)
        search_lower = search_term.lower()
        for item in root.iter("Item"):
            name = _get_text(item, "ItemName")
            if not name or search_lower not in name.lower():
                continue
            price_str = _get_text(item, "ItemPrice")
            try:
                price = float(price_str) if price_str else 0.0
            except ValueError:
                price = 0.0
            products.append(Product(
                store_id=store_id,
                store_name=store_name,
                item_code=_get_text(item, "ItemCode"),
                item_name=name,
                manufacturer_name=_get_text(item, "ManufacturerName"),
                manufacture_country=_get_text(item, "ManufactureCountry"),
                manufacturer_item_description=_get_text(item, "ManufacturerItemDescription"),
                unit_qty=_get_text(item, "UnitQty"),
                quantity=float(_get_text(item, "Quantity") or 0),
                unit_of_measure=_get_text(item, "UnitOfMeasure"),
                is_weighted=_get_text(item, "bIsWeighted") == "1",
                quantity_in_package=float(_get_text(item, "QtyInPackage") or 1),
                price=price,
                unit_of_measure_price=float(_get_text(item, "UnitOfMeasurePrice") or 0),
                allow_discount=_get_text(item, "AllowDiscount") == "1",
                item_status=int(_get_text(item, "ItemStatus") or 1),
            ))
    except Exception as e:
        logger.error(f"XML parse error for {store_name}: {e}")
    return products


class SupermarketXMLScraper:
    def __init__(self):
        self.client = httpx.AsyncClient(
            timeout=45.0,
            headers=HEADERS,
            follow_redirects=True,
        )

    async def _get_shufersal_gz_urls(self) -> list[str]:
        """סורק את דף האינדקס של שופרסל ומחלץ קישורי gz מ-Azure"""
        try:
            resp = await self.client.get(
                "https://prices.shufersal.co.il/FileObject/UpdateCategory",
                params={"catID": "2", "storeId": "001", "catName": "null", "shopId": "null"},
            )
            # חלץ כל קישורי blob.core.windows.net
            urls = re.findall(
                r'(https://pricesprodpublic\.blob\.core\.windows\.net/[^\s"&<]+\.gz[^\s"&<]*)',
                resp.text
            )
            # נקה HTML entities
            urls = [u.replace("&amp;", "&") for u in urls]
            return urls[:3]  # מקסימום 3 חנויות כדי לא להאט
        except Exception as e:
            logger.error(f"Shufersal index error: {e}")
            return []

    async def _download_and_parse_gz(self, url: str, store_id: str, store_name: str,
                                      search_term: str) -> list[Product]:
        """מוריד קובץ gz, מפורר ל-XML ומחפש"""
        try:
            resp = await self.client.get(url)
            if resp.status_code != 200:
                return []
            xml_bytes = gzip.decompress(resp.content)
            return _parse_xml_products(xml_bytes, store_id, store_name, search_term)
        except Exception as e:
            logger.error(f"GZ download/parse error ({url[:60]}): {e}")
            return []

    async def fetch_shufersal_prices(self, search_term: str) -> list[Product]:
        gz_urls = await self._get_shufersal_gz_urls()
        if not gz_urls:
            logger.warning("No Shufersal gz URLs found")
            return []

        tasks = [self._download_and_parse_gz(u, "shufersal", "שופרסל", search_term)
                 for u in gz_urls]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        products = []
        for r in results:
            if isinstance(r, list):
                products.extend(r)
        return products

    async def _get_rami_levy_gz_urls(self) -> list[str]:
        """סורק את דף הינדקס של רמי לוי"""
        try:
            resp = await self.client.get("http://www.rami-levy.co.il/api/rasham/prices")
            # נסה JSON
            if "application/json" in resp.headers.get("content-type", ""):
                data = resp.json()
                urls = []
                for entry in data if isinstance(data, list) else []:
                    if isinstance(entry, dict) and entry.get("url"):
                        urls.append(entry["url"])
                return urls[:3]
            # נסה HTML
            urls = re.findall(r'(https?://[^\s"<>]+\.gz[^\s"<>]*)', resp.text)
            return [u.replace("&amp;", "&") for u in urls[:3]]
        except Exception as e:
            logger.error(f"Rami Levy index error: {e}")
            return []

    async def fetch_rami_levy_prices(self, search_term: str) -> list[Product]:
        gz_urls = await self._get_rami_levy_gz_urls()
        if not gz_urls:
            return []
        tasks = [self._download_and_parse_gz(u, "rami_levy", "רמי לוי", search_term)
                 for u in gz_urls]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        products = []
        for r in results:
            if isinstance(r, list):
                products.extend(r)
        return products

    async def search_all_supermarkets(self, search_term: str) -> list[Product]:
        """מחפש במקביל בכל הסופרמרקטים"""
        shufersal_task = self.fetch_shufersal_prices(search_term)
        rami_levy_task = self.fetch_rami_levy_prices(search_term)
        results = await asyncio.gather(shufersal_task, rami_levy_task, return_exceptions=True)

        all_products = []
        for result in results:
            if isinstance(result, list):
                all_products.extend(result)

        all_products.sort(key=lambda p: p.price if p.price > 0 else float("inf"))
        return all_products

    async def close(self):
        await self.client.aclose()
