from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Literal


class Settings(BaseSettings):
    # ── Supabase PostgreSQL ───────────────────────────────────────────────────
    # Direct = port 5432, used by Alembic migrations
    # Pooler = port 6543, used by FastAPI runtime (PgBouncer)
    DATABASE_URL_DIRECT: str
    DATABASE_URL_POOLER: str

    # ── JWT ───────────────────────────────────────────────────────────────────
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    JWT_ADMIN_TOKEN_EXPIRE_MINUTES: int = 30

    # ── Cryptographic keys ────────────────────────────────────────────────────
    AUDIT_HMAC_KEY: str
    ED25519_PRIVATE_KEY: str
    ED25519_PUBLIC_KEY: str
    AES_ENCRYPTION_KEY: str

    # ── 2Factor.in SMS ────────────────────────────────────────────────────────
    TWO_FACTOR_API_KEY: str = ""

    # ── Application ───────────────────────────────────────────────────────────
    CORS_ORIGINS: str = "http://localhost:5173"
    SECURE_STORAGE_PATH: str = "./secure_storage"
    STORAGE_BACKEND: Literal["local", "r2", "supabase"] = "local"
    R2_ACCOUNT_ID: str = ""
    R2_BUCKET_NAME: str = ""
    R2_ACCESS_KEY_ID: str = ""
    R2_SECRET_ACCESS_KEY: str = ""
    SUPABASE_STORAGE_ENDPOINT: str = ""
    SUPABASE_STORAGE_REGION: str = ""
    SUPABASE_STORAGE_BUCKET_NAME: str = ""
    SUPABASE_STORAGE_ACCESS_KEY_ID: str = ""
    SUPABASE_STORAGE_SECRET_ACCESS_KEY: str = ""
    ENV: str = "development"
    LOG_LEVEL: str = "INFO"

    # ── Computed properties ───────────────────────────────────────────────────
    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def is_development(self) -> bool:
        return self.ENV == "development"

    @property
    def is_postgresql(self) -> bool:
        return "postgresql" in self.DATABASE_URL_POOLER
    model_config = {"env_file": ".env", "extra": "ignore"}


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

