from __future__ import annotations

import logging
from typing import Optional
from functools import lru_cache

from supabase import create_client, Client

from app.config import get_settings

logger = logging.getLogger(__name__)


@lru_cache()
def get_supabase() -> Client:
    settings = get_settings()
    return create_client(settings.supabase_url, settings.supabase_service_key)


async def save_price(
    product_id: str,
    store_id: str,
    price: float,
    url: Optional[str] = None,
) -> dict:
    db = get_supabase()
    result = (
        db.table("prices")
        .insert({"product_id": product_id, "store_id": store_id, "price": price, "url": url})
        .execute()
    )
    return result.data[0] if result.data else {}


async def get_cached_prices(product_id: str, max_age_minutes: int = 60) -> list[dict]:
    db = get_supabase()
    result = (
        db.table("prices")
        .select("*, stores(name, url, type)")
        .eq("product_id", product_id)
        .gte("scraped_at", f"now() - interval '{max_age_minutes} minutes'")
        .order("price")
        .execute()
    )
    return result.data or []


async def save_search(phone: str, query: str, results_count: int = 0) -> dict:
    db = get_supabase()
    result = (
        db.table("searches")
        .insert({"phone": phone, "query": query, "results_count": results_count})
        .execute()
    )
    return result.data[0] if result.data else {}


async def get_user(phone: str) -> Optional[dict]:
    db = get_supabase()
    result = (
        db.table("users")
        .select("*")
        .eq("phone", phone)
        .single()
        .execute()
    )
    return result.data


async def upsert_user(phone: str, name: Optional[str] = None) -> dict:
    db = get_supabase()
    result = (
        db.table("users")
        .upsert({"phone": phone, "name": name}, on_conflict="phone")
        .execute()
    )
    return result.data[0] if result.data else {}


async def get_stores(store_type: Optional[str] = None) -> list[dict]:
    db = get_supabase()
    query = db.table("stores").select("*").eq("active", True)
    if store_type:
        query = query.eq("type", store_type)
    result = query.execute()
    return result.data or []
