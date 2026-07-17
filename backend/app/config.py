"""Application configuration using pydantic-settings."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment and .env file."""

    APP_ENV: str = "development"
    APP_MODE: str = "mock"  # "mock" or "llm"

    # LLM configuration (optional, only needed in llm mode)
    LLM_BASE_URL: str | None = None
    LLM_API_KEY: str | None = None
    LLM_MODEL: str | None = None
    LLM_TIMEOUT: int = 60

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./tonemirror.db"

    # Frontend
    FRONTEND_ORIGIN: str = "http://localhost:5173"

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


settings = Settings()
