from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "CareModel AI"
    app_env: str = "development"
    secret_key: str = "dev-only-change-me"
    access_token_expire_minutes: int = 480

    database_url: str = ""
    sqlite_fallback_url: str = f"sqlite:///{ROOT_DIR / 'data' / 'caremodel.db'}"
    validation_database_url: str = ""

    upload_dir: str = str(ROOT_DIR / "data" / "uploads")
    max_upload_mb: int = 20
    data_retention_days: int = 90

    llm_provider: str = "demo"
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    llm_base_url: str = "https://api.openai.com/v1"
    llm_timeout_seconds: int = 45
    llm_max_calls_per_workflow: int = 12

    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    demo_email: str = "demo@caremodel.ai"
    demo_password: str = "CareModelDemo123!"

    @property
    def cors_origin_list(self) -> list[str]:
        origins = [item.strip() for item in self.cors_origins.split(",") if item.strip()]
        for extra in ("http://localhost:3000", "http://127.0.0.1:3000"):
            if extra not in origins:
                origins.append(extra)
        return origins

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def live_llm_configured(self) -> bool:
        provider = (self.llm_provider or "demo").strip().lower()
        return provider not in {"", "demo"} and bool(self.llm_api_key.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()
