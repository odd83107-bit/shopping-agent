from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    gemini_api_key: str = ""
    database_url: str = "sqlite+aiosqlite:///./shopping.db"
    redis_url: str = "redis://localhost:6379"

    whatsapp_api_key: str = ""
    whatsapp_phone_id: str = ""
    whatsapp_webhook_secret: str = ""

    bright_data_username: str = ""
    bright_data_password: str = ""
    apify_api_key: str = ""

    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_key: str = ""

    cardcom_terminal: str = ""
    cardcom_username: str = ""
    cardcom_api_key: str = ""

    app_url: str = "http://localhost:8000"
    secret_key: str = "dev-secret-change-in-prod"

    # Cache TTL in seconds
    cache_ttl_electronics: int = 3600      # שעה
    cache_ttl_food: int = 1800             # 30 דקות
    cache_ttl_clothing: int = 21600        # 6 שעות

    class Config:
        env_file = ".env"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
