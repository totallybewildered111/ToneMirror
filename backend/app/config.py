"""Application configuration using pydantic-settings.

Supports three running modes:
- mock:   pure local demo, no external API calls
- llm:    real LLM API with optional fallback
- hybrid: local rule engine + LLM combined analysis
"""

from __future__ import annotations

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment and .env file."""

    # ── General ──
    APP_ENV: str = "development"
    APP_MODE: str = "mock"  # "mock" | "llm" | "hybrid"
    APP_VERSION: str = "0.3.0"

    # ── LLM provider ──
    LLM_PROVIDER: str = "openai_compatible"
    LLM_BASE_URL: str | None = None
    LLM_API_KEY: str | None = None
    LLM_MODEL: str | None = None
    LLM_API_STYLE: str = "chat_completions"  # "chat_completions" | "responses"

    # ── LLM tuning ──
    LLM_TIMEOUT_SECONDS: int = 60
    LLM_MAX_RETRIES: int = 2
    LLM_TEMPERATURE: float = 0.2
    LLM_MAX_OUTPUT_TOKENS: int = 4000

    # ── Feature flags ──
    LLM_ENABLE_JSON_REPAIR: bool = True
    LLM_ENABLE_FALLBACK: bool = True
    LLM_FALLBACK_MODE: str = "mock"  # "mock" | "rule"
    LLM_REWRITE_PARALLEL: bool = True
    LLM_ENABLE_CONSISTENCY_REVIEW: bool = True

    # ── Runtime config ──
    ALLOW_RUNTIME_LLM_CONFIG: bool = True
    RUNTIME_CONFIG_PATH: str = "./data/runtime_llm_config.json"
    RUNTIME_SECRET_PATH: str = "./data/runtime_llm_secret.bin"
    SECRET_KEY_PATH: str = "./data/.secret_key"
    CONFIG_MASTER_KEY: str = ""

    # ── Admin security ──
    LLM_ADMIN_LOCAL_ONLY: bool = True
    LLM_ADMIN_TOKEN: str = ""
    ALLOW_PRIVATE_LLM_ENDPOINTS: bool = True

    # ── Database ──
    DATABASE_URL: str = "sqlite+aiosqlite:///./tone_mirror.db"

    # ── Frontend ──
    FRONTEND_ORIGIN: str = "http://localhost:5173"

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }

    # ── Runtime resolved values (set during validate) ──────────────────────
    _active_mode: str | None = None

    @property
    def active_mode(self) -> str:
        """Return the mode the app is actually running in (may differ from configured)."""
        return self._active_mode or self.APP_MODE

    @property
    def llm_configured(self) -> bool:
        """True when all LLM connection parameters are present."""
        return bool(self.LLM_BASE_URL and self.LLM_API_KEY and self.LLM_MODEL)

    @property
    def masked_model(self) -> str:
        """Return a masked model name safe for display."""
        if not self.LLM_MODEL:
            return "N/A"
        m = self.LLM_MODEL
        if len(m) <= 8:
            return m[:2] + "***"
        return m[:4] + "***" + m[-4:]

    @property
    def masked_base_url(self) -> str:
        """Return a masked base URL safe for display."""
        if not self.LLM_BASE_URL:
            return "N/A"
        return self.LLM_BASE_URL.split("//")[0] + "//***" if "//" in self.LLM_BASE_URL else "***"

    def validate(self) -> None:
        """Validate configuration at startup.

        Rules:
        - mock mode: nothing required.
        - llm mode without key:
            - if fallback allowed: auto-degrade to mock, log warning.
            - if fallback disabled: raise ValueError.
        - hybrid mode without key:
            - auto-degrade to rule + mock, no error.
        - Strip trailing slashes from base URL.
        - Range-check numeric fields.
        """
        # Normalise base URL
        if self.LLM_BASE_URL:
            self.LLM_BASE_URL = self.LLM_BASE_URL.rstrip("/")

        # Range checks
        if self.LLM_TIMEOUT_SECONDS < 5 or self.LLM_TIMEOUT_SECONDS > 300:
            raise ValueError(
                f"LLM_TIMEOUT_SECONDS must be between 5 and 300, got {self.LLM_TIMEOUT_SECONDS}"
            )
        if self.LLM_MAX_RETRIES < 0 or self.LLM_MAX_RETRIES > 5:
            raise ValueError(
                f"LLM_MAX_RETRIES must be between 0 and 5, got {self.LLM_MAX_RETRIES}"
            )
        if self.LLM_TEMPERATURE < 0.0 or self.LLM_TEMPERATURE > 2.0:
            raise ValueError(
                f"LLM_TEMPERATURE must be between 0.0 and 2.0, got {self.LLM_TEMPERATURE}"
            )
        if self.LLM_MAX_OUTPUT_TOKENS < 100 or self.LLM_MAX_OUTPUT_TOKENS > 32000:
            raise ValueError(
                f"LLM_MAX_OUTPUT_TOKENS must be between 100 and 32000, got {self.LLM_MAX_OUTPUT_TOKENS}"
            )
        if self.LLM_API_STYLE not in ("chat_completions", "responses"):
            raise ValueError(
                f"LLM_API_STYLE must be 'chat_completions' or 'responses', got '{self.LLM_API_STYLE}'"
            )
        if self.APP_MODE not in ("mock", "llm", "hybrid"):
            raise ValueError(
                f"APP_MODE must be 'mock', 'llm', or 'hybrid', got '{self.APP_MODE}'"
            )

        # Mode-specific logic
        if self.APP_MODE == "mock":
            self._active_mode = "mock"
            return

        if self.APP_MODE == "llm" and not self.llm_configured:
            if self.LLM_ENABLE_FALLBACK:
                self._active_mode = "fallback"
                # Will be logged at startup
            else:
                raise ValueError(
                    "APP_MODE='llm' but LLM is not configured (LLM_BASE_URL, LLM_API_KEY, "
                    "LLM_MODEL are all required). Set LLM_ENABLE_FALLBACK=true to allow "
                    "automatic fallback to mock mode."
                )
            return

        if self.APP_MODE == "hybrid" and not self.llm_configured:
            self._active_mode = "fallback"
            return

        self._active_mode = self.APP_MODE


settings = Settings()
