from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    app_env: str = "local"
    app_name: str = "QadamAI"
    log_level: str = "INFO"

    database_url: str = ""
    database_url_direct: str = ""  # Neon без "-pooler"; используется Alembic
    db_pool_size: int = 5
    db_max_overflow: int = 5
    db_pool_recycle: int = 300
    db_connect_timeout: int = 15

    ai_provider: str = "gemini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.8-flash"
    gemini_fallback_model: str = "gemini-3.5-flash-lite"
    ai_timeout_seconds: float = 60
    ai_max_retries: int = 3
    ai_max_output_tokens: int = 4096
    ai_temperature: float = 0.7
    ai_top_p: float = 0.9
    ai_top_k: int = 40
    hh_api_client_id: str = ""
    hh_api_client_secret: str = ""
    jooble_api_key: str = ""
    ai_max_context_chars: int = 24000
    ai_history_messages: int = 20

    redis_url: str = ""
    rate_limit_per_minute: int = 120
    ai_rate_limit_per_minute: int = 10
    ai_rate_limit_per_day: int = 100

    telegram_bot_token: str = ""
    telegram_bot_username: str = ""
    webapp_url: str = ""
    init_data_max_age_seconds: int = 86400

    cors_origins: str = "http://localhost:5173"
    reminder_poll_seconds: int = 60  # без Redis
    reminder_max_idle_seconds: int = 1800  # с Redis: страховочная проверка
    default_timezone: str = "Asia/Tashkent"

    @property
    def webapp_ready(self):
        from urllib.parse import urlsplit

        try:
            url = urlsplit(self.webapp_url)
            host = url.hostname or ""
            return (
                url.scheme == "https"
                and "." in host
                and not url.username
                and not any(
                    x in host
                    for x in ("example.", "your", "localhost", "placeholder", ".test", "your-app")
                )
            )
        except ValueError:
            return False

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"

    @property
    def cors_origin_list(self) -> list[str]:
        items = (x.strip().rstrip("/") for x in self.cors_origins.split(","))
        return [x for x in items if x not in ("", "*")]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
