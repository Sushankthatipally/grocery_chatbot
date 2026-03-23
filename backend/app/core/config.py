from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "GroceryLens API"
    environment: Literal["development", "test", "production"] = "development"
    api_v1_prefix: str = "/api/v1"
    mongodb_uri: str = "mongodb://localhost:27017/bills"
    mongodb_database: str = "bills"
    redis_url: str = "redis://localhost:6379/0"
    cors_origins: str = "http://localhost:3000"
    storage_mode: Literal["local", "supabase"] = "local"
    upload_dir: str = "uploads"
    demo_user_id: str = "demo-user"
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_key: str = ""
    google_cloud_project: str = ""
    google_application_credentials: str = ""
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    gemini_api_base_url: str = "https://generativelanguage.googleapis.com/v1beta"
    gemini_timeout_seconds: int = 60
    ocr_provider: Literal["auto", "google", "tesseract"] = "auto"
    ocr_language: str = "eng"
    tesseract_cmd: str = ""
    max_ocr_pages: int = 5
    max_upload_size_mb: int = 10
    chat_cache_ttl_seconds: int = 21600
    telegram_bot_token: str = ""
    telegram_bot_mode: Literal["off", "polling", "webhook"] = "off"
    telegram_poll_interval_seconds: int = 5
    telegram_default_user_id: str = "demo-user"
    telegram_webhook_secret: str = "change-me"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
