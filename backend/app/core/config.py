from functools import lru_cache
from typing import Literal

from pydantic import AnyHttpUrl, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        case_sensitive=False,
        extra='ignore',
    )

    # ── App ──────────────────────────────────────────────────────
    ENV: Literal['development', 'staging', 'production'] = 'development'
    BACKEND_URL: str = 'http://localhost:8000'
    ALLOWED_ORIGINS: list[str] = ['http://localhost:3000', 'http://localhost:3001']

    # ── Database ────────────────────────────────────────────────
    DATABASE_URL: str = 'postgresql+asyncpg://postgres:devpassword@localhost:5432/qrdine'

    # ── Supabase ────────────────────────────────────────────────
    SUPABASE_URL: str = ''
    SUPABASE_SERVICE_ROLE_KEY: str = ''
    SUPABASE_JWT_SECRET: str = ''

    # ── Redis ────────────────────────────────────────────────────
    REDIS_URL: str = 'redis://localhost:6379'

    # ── JWT ──────────────────────────────────────────────────────
    JWT_SECRET_KEY: str = 'change-me-to-a-random-32-char-string'
    JWT_ALGORITHM: str = 'HS256'
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # ── Paymob ───────────────────────────────────────────────────
    PAYMOB_API_KEY: str = ''
    PAYMOB_INTEGRATION_ID_CARD: str = ''
    PAYMOB_INTEGRATION_ID_MEEZA: str = ''
    PAYMOB_IFRAME_ID: str = ''
    PAYMOB_HMAC_SECRET: str = ''

    # ── Unifonic ─────────────────────────────────────────────────
    UNIFONIC_APP_SID: str = ''
    UNIFONIC_SENDER_ID: str = 'QRDINE'

    # ── 360Dialog ────────────────────────────────────────────────
    DIALOG360_WEBHOOK_SECRET: str = ''

    # ── Foodics ──────────────────────────────────────────────────
    FOODICS_WEBHOOK_SECRET: str = ''

    # ── Sentry ───────────────────────────────────────────────────
    SENTRY_DSN: str = ''

    @computed_field
    @property
    def is_production(self) -> bool:
        return self.ENV == 'production'

    @computed_field
    @property
    def celery_broker_url(self) -> str:
        return self.REDIS_URL

    @computed_field
    @property
    def celery_result_backend(self) -> str:
        return self.REDIS_URL


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
