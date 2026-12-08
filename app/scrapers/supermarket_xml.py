"""
Israeli supermarket price scraper using government-mandated XML files.
All large supermarket chains are LEGALLY REQUIRED to publish prices publicly.
This is 100% free, no anti-bot, no proxies needed.
"""
import asyncio
import httpx
from dataclasses import dataclass
from typing import AsyncGenerator
from xml.etree import ElementTree as ET
import logging

logger = logging.getLogger(__name__)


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


# URLs של XMLים ממשלתיים - מתעדכנים כל יום
SUPERMARKET_SOURCES = {
    "shufersal": {
        "name": "שופרסל",
        "prices_url": "https://prices.shufersal.co.il/FileObject/UpdateCategory?catID=2&storeId=0",
        "type": "xml_gz"
    },
    "rami_levy": {
        "name": "רמי לוי",
        "prices_url": "http://www.rami-levy.co.il/api/rasham/prices",
        "type": "xml_gz"
    },
    "victory": {
        "name": "ויקטורי",
        "prices_url": "https://matrixcatalog.co.il/NBCompetitionData.aspx",
        "type": "xml_gz"
    },
    "mega": {
        "name": "מגה",
        "prices_url": "https://publishprice.mega.co.il/",
        "type": "xml_gz"
    },
    "yohananof": {
        "name": "יוחננוף",
        "prices_url": "https://yohananof.co.il/prices/",
        "type": "xml"
    },
}


class SupermarketXMLScraper:
    """
    מוריד ומפרסר XMLים ממשלתיים של רשתות מזון.
    חינם לחלוטין - אין צורך ב-proxies.
    """

    def __init__(self):
        self.client = httpx.AsyncClient(
            timeout=30.0,
            headers={
                "User-Agent": "Mozilla/5.0 (compatible; PriceBot/1.0)"
            }
        )

    async def fetch_shufersal_prices(self, search_term: str) -> list[Product]:
        """מביא מחירים משופרסל XML"""
        products = []
        try:
            # שופרסל מפרסם רשימת קבצים
            index_url = "https://prices.shufersal.co.il/FileObject/UpdateCategory?catID=2&storeId=0"
            response = await self.client.get(index_url)

            if response.status_code == 200:
                # פרסור XML
                root = ET.fromstring(response.content)
                for item in root.findall(".//Item"):
                    name = self._get_text(item, "ItemName")
                    if search_term.lower() in name.lower():
                        price_str = self._get_text(item, "ItemPrice")
                        products.append(Product(
                            store_id="shufersal",
                            store_name="שופרסל",
                            item_code=self._get_text(item, "ItemCode"),
                            item_name=name,
                            manufacturer_name=self._get_text(item, "ManufacturerName"),
                            manufacture_country=self._get_text(item, "ManufactureCountry"),
                            manufacturer_item_description=self._get_text(item, "ManufacturerItemDescription"),
                            unit_qty=self._get_text(item, "UnitQty"),
                            quantity=float(self._get_text(item, "Quantity") or 0),
                            unit_of_measure=self._get_text(item, "UnitOfMeasure"),
                            is_weighted=self._get_text(item, "bIsWeighted") == "1",
                            quantity_in_package=float(self._get_text(item, "QtyInPackage") or 1),
                            price=float(price_str) if price_str else 0.0,
                            unit_of_measure_price=float(self._get_text(item, "UnitOfMeasurePrice") or 0),
                            allow_discount=self._get_text(item, "AllowDiscount") == "1",
                            item_status=int(self._get_text(item, "ItemStatus") or 1),
                        ))
        except Exception as e:
            logger.error(f"Error fetching Shufersal prices: {e}")

        return products

    async def fetch_rami_levy_prices(self, search_term: str) -> list[Product]:
        """מביא מחירים מרמי לוי XML"""
        products = []
        try:
            url = "http://www.rami-levy.co.il/api/rasham/prices"
            response = await self.client.get(url)

            if response.status_code == 200:
                root = ET.fromstring(response.content)
                for item in root.findall(".//Item"):
                    name = self._get_text(item, "ItemName")
                    if search_term.lower() in name.lower():
                        price_str = self._get_text(item, "ItemPrice")
                        products.append(Product(
                            store_id="rami_levy",
                            store_name="רמי לוי",
                            item_code=self._get_text(item, "ItemCode"),
                            item_name=name,
                            manufacturer_name=self._get_text(item, "ManufacturerName"),
                            manufacture_country="",
                            manufacturer_item_description="",
                            unit_qty=self._get_text(item, "UnitQty"),
                            quantity=float(self._get_text(item, "Quantity") or 0),
                            unit_of_measure=self._get_text(item, "UnitOfMeasure"),
                            is_weighted=False,
                            quantity_in_package=1,
                            price=float(price_str) if price_str else 0.0,
                            unit_of_measure_price=float(self._get_text(item, "UnitOfMeasurePrice") or 0),
                            allow_discount=True,
                            item_status=1,
                        ))
        except Exception as e:
            logger.error(f"Error fetching Rami Levy prices: {e}")

        return products

    async def search_all_supermarkets(self, search_term: str) -> list[Product]:
        """מחפש במקביל בכל הסופרמרקטים"""
        tasks = [
            self.fetch_shufersal_prices(search_term),
            self.fetch_rami_levy_prices(search_term),
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        all_products = []
        for result in results:
            if isinstance(result, list):
                all_products.extend(result)

        # מיון לפי מחיר
        all_products.sort(key=lambda p: p.price)
        return all_products

    def _get_text(self, element, tag: str) -> str:
        child = element.find(tag)
        return child.text.strip() if child is not None and child.text else ""

    async def close(self):
        await self.client.aclose()
