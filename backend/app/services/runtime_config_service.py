"""Runtime configuration service for LLM settings.

Reads/writes a JSON config file at backend/data/runtime_llm_config.json.
Supports atomic writes, backup, corruption recovery, and default restoration.
"""

from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any

from app.logging_config import get_logger

logger = get_logger(__name__)

_DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"
_CONFIG_FILE = _DATA_DIR / "runtime_llm_config.json"
_BACKUP_FILE = _DATA_DIR / "runtime_llm_config.json.bak"

# Default configuration values
DEFAULT_CONFIG: dict[str, Any] = {
    "mode": "mock",
    "provider": "custom",
    "base_url": "",
    "model": "",
    "api_style": "chat_completions",
    "timeout_seconds": 60,
    "max_retries": 2,
    "temperature": 0.2,
    "max_output_tokens": 4000,
    "rewrite_parallel": True,
    "consistency_review_enabled": True,
    "json_repair_enabled": True,
    "fallback_enabled": True,
    "fallback_mode": "mock",
}


class RuntimeConfigService:
    """Manages the runtime LLM configuration JSON file."""

    def __init__(self, config_path: Path | None = None) -> None:
        self._config_path = config_path or _CONFIG_FILE
        self._backup_path = self._config_path.with_suffix(".json.bak")

    @property
    def config_path(self) -> Path:
        return self._config_path

    def exists(self) -> bool:
        return self._config_path.exists()

    def read(self) -> dict[str, Any] | None:
        """Read the runtime config file. Returns None if missing or corrupt."""
        if not self._config_path.exists():
            return None
        try:
            text = self._config_path.read_text(encoding="utf-8")
            data = json.loads(text)
            if not isinstance(data, dict):
                logger.warning("Runtime config is not a dict, falling back to backup")
                return self._read_backup()
            return data
        except (json.JSONDecodeError, OSError) as exc:
            logger.warning("Runtime config corrupted (%s), trying backup", exc)
            return self._read_backup()

    def _read_backup(self) -> dict[str, Any] | None:
        if not self._backup_path.exists():
            return None
        try:
            text = self._backup_path.read_text(encoding="utf-8")
            return json.loads(text)
        except (json.JSONDecodeError, OSError):
            logger.error("Backup config also corrupted")
            return None

    def write(self, config: dict[str, Any]) -> None:
        """Atomically write the config to disk with backup."""
        self._config_path.parent.mkdir(parents=True, exist_ok=True)

        # Backup existing config
        if self._config_path.exists():
            try:
                shutil.copy2(self._config_path, self._backup_path)
            except OSError as exc:
                logger.warning("Cannot create backup: %s", exc)

        # Atomic write using temp file + rename
        try:
            fd, tmp_path = tempfile.mkstemp(
                dir=str(self._config_path.parent), suffix=".tmp"
            )
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
                f.write("\n")

            # On Windows, we need to remove the target first
            if self._config_path.exists():
                self._config_path.unlink()
            os.rename(tmp_path, str(self._config_path))
            logger.info("Runtime config saved to %s", self._config_path)
        except OSError as exc:
            # Clean up temp file on failure
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            logger.error("Failed to write runtime config: %s", exc)
            raise

    def reset_to_default(self) -> dict[str, Any]:
        """Remove the config file and return defaults."""
        if self._config_path.exists():
            try:
                self._config_path.unlink()
                logger.info("Runtime config reset to defaults")
            except OSError as exc:
                logger.error("Cannot remove runtime config: %s", exc)
        if self._backup_path.exists():
            try:
                self._backup_path.unlink()
            except OSError:
                pass
        return dict(DEFAULT_CONFIG)

    def merge_with_defaults(self, config: dict[str, Any]) -> dict[str, Any]:
        """Merge partial config with defaults."""
        result = dict(DEFAULT_CONFIG)
        result.update({k: v for k, v in config.items() if k in DEFAULT_CONFIG})
        return result


# Module-level singleton
_runtime_config_service: RuntimeConfigService | None = None


def get_runtime_config_service() -> RuntimeConfigService:
    global _runtime_config_service
    if _runtime_config_service is None:
        config_path = os.environ.get("RUNTIME_CONFIG_PATH")
        _runtime_config_service = RuntimeConfigService(
            config_path=Path(config_path) if config_path else None,
        )
    return _runtime_config_service
