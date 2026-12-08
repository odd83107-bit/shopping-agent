"""
Cache Manager - Redis עם fallback לזיכרון.
שומר מחירים ומונע בקשות מיותרות לאתרים.
"""
import json
import time
import logging
from typing import Optional, Any

logger = logging.getLogger(__name__)


class MemoryCache:
    """Cache פשוט בזיכרון - עובד ללא Redis"""
    def __init__(self):
        self._store: dict = {}

    def get(self, key: str) -> Optional[Any]:
        entry = self._store.get(key)
        if not entry:
            return None
        if time.time() > entry["expires"]:
            del self._store[key]
            return None
        return entry["value"]

    def set(self, key: str, value: Any, ttl: int = 3600):
        self._store[key] = {
            "value": value,
            "expires": time.time() + ttl
        }

    def delete(self, key: str):
        self._store.pop(key, None)

    def stats(self) -> dict:
        active = sum(1 for e in self._store.values() if time.time() < e["expires"])
        return {"total_keys": len(self._store), "active_keys": active, "type": "memory"}


class CacheManager:
    """
    מנהל cache חכם.
    מנסה Redis קודם, אם לא זמין - משתמש בזיכרון.
    """

    def __init__(self, redis_url: str = None):
        self.redis = None
        self.memory = MemoryCache()
        self._use_redis = False

        if redis_url:
            try:
                import redis as redis_lib
                self.redis = redis_lib.from_url(redis_url, decode_responses=True)
                self.redis.ping()
                self._use_redis = True
                logger.info("Cache: Redis connected")
            except Exception:
                logger.info("Cache: Redis not available, using memory cache")

    def _key(self, store: str, query: str) -> str:
        return f"price:{store}:{query.lower().strip()}"

    def get_prices(self, store: str, query: str) -> Optional[list]:
        key = self._key(store, query)
        if self._use_redis:
            data = self.redis.get(key)
            return json.loads(data) if data else None
        return self.memory.get(key)

    def set_prices(self, store: str, query: str, products: list, ttl: int = 3600):
        key = self._key(store, query)
        if self._use_redis:
            self.redis.setex(key, ttl, json.dumps(products, ensure_ascii=False, default=str))
        else:
            self.memory.set(key, products, ttl)

    def stats(self) -> dict:
        if self._use_redis:
            info = self.redis.info()
            return {
                "type": "redis",
                "used_memory": info.get("used_memory_human"),
                "connected_clients": info.get("connected_clients"),
            }
        return self.memory.stats()
