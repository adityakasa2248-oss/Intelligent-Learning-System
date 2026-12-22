"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "PS-4 Intelligent Learning System"
    APP_ENV: str = "development"
    API_V1_PREFIX: str = "/api/v1"

    DATABASE_URL: str = "postgresql+psycopg2://ps4_user:ps4_dev_password@localhost:5432/ps4_learning"
    TEST_DATABASE_URL: str = ""

    # Supabase Auth configuration
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_JWT_SECRET: str = ""

    SECRET_KEY: str = ""
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    DEFAULT_MAX_QUESTIONS: int = 18

    SEED_TEACHER_EMAIL: str = ""
    SEED_TEACHER_PASSWORD: str = ""
    SEED_STUDENT_EMAIL: str = ""
    SEED_STUDENT_PASSWORD: str = ""

    # AI-Powered Adaptive Question Generation (supports Google Gemini or OpenAI via compatible endpoint)
    AI_PROVIDER: str = "gemini"  # "gemini" | "openai"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    GEMINI_BASE_URL: str = "https://generativelanguage.googleapis.com/v1beta/openai"

    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"

    AI_QUESTION_GEN_ENABLED: bool = True
    AI_QUESTION_TIMEOUT_SECONDS: float = 15.0
    AI_MAX_GENERATED_PER_SESSION: int = 16
    AI_MAX_GENERATION_RETRIES: int = 2
    AI_SIMILARITY_THRESHOLD: float = 0.58

    @field_validator("DATABASE_URL", "TEST_DATABASE_URL", mode="before")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        """Ensure cloud postgres:// or postgresql:// URLs use SQLAlchemy's psycopg2 driver."""
        if not isinstance(value, str):
            return value
        url = value.strip()
        if url.startswith("postgres://"):
            return "postgresql+psycopg2://" + url[len("postgres://"):]
        if url.startswith("postgresql://"):
            return "postgresql+psycopg2://" + url[len("postgresql://"):]
        return url

    @property
    def active_ai_provider(self) -> str:
        provider = self.AI_PROVIDER.strip().lower()
        if provider == "gemini":
            return "gemini"
        if provider == "openai":
            return "openai"
        if self.GEMINI_API_KEY.strip():
            return "gemini"
        return "openai"

    @property
    def active_ai_api_key(self) -> str:
        if self.active_ai_provider == "gemini":
            return self.GEMINI_API_KEY.strip() or self.OPENAI_API_KEY.strip()
        return self.OPENAI_API_KEY.strip()

    @property
    def active_ai_model(self) -> str:
        if self.active_ai_provider == "gemini":
            return self.GEMINI_MODEL.strip() or "gemini-3.5-flash-lite"
        return self.OPENAI_MODEL.strip() or "gpt-4o-mini"

    @property
    def active_ai_base_url(self) -> str:
        if self.active_ai_provider == "gemini":
            return (self.GEMINI_BASE_URL.strip() or "https://generativelanguage.googleapis.com/v1beta/openai").rstrip("/")
        return (self.OPENAI_BASE_URL.strip() or "https://api.openai.com/v1").rstrip("/")

    @property
    def ai_generation_ready(self) -> bool:
        return bool(self.AI_QUESTION_GEN_ENABLED and self.active_ai_api_key)

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    def get_secret_key(self) -> str:
        if not self.SECRET_KEY or len(self.SECRET_KEY) < 16:
            raise RuntimeError(
                "SECRET_KEY environment variable must be set to a random string of at least 16 characters."
            )
        return self.SECRET_KEY


@lru_cache
def get_settings() -> Settings:
    return Settings()
