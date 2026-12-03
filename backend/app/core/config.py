from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[3]
STORAGE_DIR = BASE_DIR / "storage"
STORAGE_DIR.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / "backend" / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "AI Video Studio"
    APP_ENV: str = "development"
    API_V1_PREFIX: str = "/api/v1"

    SECRET_KEY: str = "dev-only-insecure-secret-change-in-production"
    ENCRYPTION_KEY: str = ""
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    # Cloud Database (Supabase PostgreSQL). If empty, uses local SQLite ONLY for schema/dev fallback.
    DATABASE_URL: str = ""

    # Supabase Object Storage
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_STORAGE_BUCKET: str = "ai-video-studio-media"

    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Upload limits (100 MB default for direct/signed uploads)
    MAX_UPLOAD_SIZE_BYTES: int = 100 * 1024 * 1024

    # Optional Free-Tier Cloud AI Providers
    GROQ_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    HF_API_TOKEN: str = ""
    OPENROUTER_API_KEY: str = ""
    CLOUDFLARE_ACCOUNT_ID: str = ""
    CLOUDFLARE_API_TOKEN: str = ""

    @property
    def effective_database_url(self) -> str:
        if self.DATABASE_URL.strip():
            return self.DATABASE_URL.strip()
        return f"sqlite:///{(STORAGE_DIR / 'dev_fallback.db').as_posix()}"

    @property
    def is_cloud_database(self) -> bool:
        return bool(self.DATABASE_URL.strip()) and not self.DATABASE_URL.startswith("sqlite")

    @property
    def is_supabase_storage_configured(self) -> bool:
        return bool(self.SUPABASE_URL.strip() and self.SUPABASE_SERVICE_ROLE_KEY.strip())

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()
