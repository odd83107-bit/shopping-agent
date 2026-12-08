import httpx
from app.config import get_settings

settings = get_settings()

HEADERS_ANON = {
    "apikey": settings.supabase_anon_key,
    "Authorization": f"Bearer {settings.supabase_anon_key}",
    "Content-Type": "application/json",
}

HEADERS_SERVICE = {
    "apikey": settings.supabase_service_key,
    "Authorization": f"Bearer {settings.supabase_service_key}",
    "Content-Type": "application/json",
    "Prefer": "return=representation",
}


def _url(table: str) -> str:
    return f"{settings.supabase_url}/rest/v1/{table}"


async def insert(table: str, data: dict) -> dict:
    async with httpx.AsyncClient() as client:
        r = await client.post(_url(table), json=data, headers=HEADERS_SERVICE)
        r.raise_for_status()
        return r.json()


async def select(table: str, filters: dict | None = None, limit: int = 100) -> list:
    params = {"limit": limit}
    if filters:
        params.update(filters)
    async with httpx.AsyncClient() as client:
        r = await client.get(_url(table), params=params, headers=HEADERS_SERVICE)
        r.raise_for_status()
        return r.json()


async def upsert(table: str, data: dict, on_conflict: str = "id") -> dict:
    headers = {**HEADERS_SERVICE, "Prefer": f"resolution=merge-duplicates,return=representation"}
    async with httpx.AsyncClient() as client:
        r = await client.post(_url(table), json=data, headers=headers,
                              params={"on_conflict": on_conflict})
        r.raise_for_status()
        return r.json()


async def save_search(phone: str, query: str, results_count: int):
    try:
        await insert("searches", {"phone": phone, "query": query, "results_count": results_count})
    except Exception:
        pass


async def get_or_create_user(phone: str) -> dict:
    rows = await select("users", {"phone": f"eq.{phone}"}, limit=1)
    if rows:
        return rows[0]
    result = await insert("users", {"phone": phone})
    if isinstance(result, list):
        return result[0]
    return result
