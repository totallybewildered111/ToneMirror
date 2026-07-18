"""Encrypted storage for API keys using Fernet symmetric encryption.

Security rules:
- API key is encrypted with Fernet before writing to disk
- Encryption key is stored in a separate file, not in git
- If no master key is provided, a machine-local key is auto-generated
- Never falls back to plaintext storage
- Never logs or prints the key or ciphertext
"""

from __future__ import annotations

import base64
import os
import secrets
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

from app.logging_config import get_logger

logger = get_logger(__name__)

# Default paths (relative to backend root)
_DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"
_SECRET_FILE = _DATA_DIR / "runtime_llm_secret.bin"
_KEY_FILE = _DATA_DIR / ".secret_key"


class SecretStorageError(Exception):
    """Raised when secret storage operations fail."""


class SecretStorageService:
    """Manages encrypted API key storage."""

    def __init__(
        self,
        secret_path: Path | None = None,
        key_path: Path | None = None,
        master_key: str | None = None,
    ) -> None:
        self._secret_path = secret_path or _SECRET_FILE
        self._key_path = key_path or _KEY_FILE
        self._master_key = master_key
        self._fernet: Fernet | None = None

    def _ensure_data_dir(self) -> None:
        self._secret_path.parent.mkdir(parents=True, exist_ok=True)

    def _get_fernet(self) -> Fernet:
        """Lazily initialize the Fernet instance."""
        if self._fernet is not None:
            return self._fernet

        key_bytes: bytes

        if self._master_key:
            # Derive Fernet key from master key
            key_bytes = base64.urlsafe_b64encode(
                self._master_key.encode().ljust(32, b"\0")[:32]
            )
        elif self._key_file_exists():
            key_bytes = self._read_key_file()
        else:
            key_bytes = self._generate_and_save_key()

        self._fernet = Fernet(key_bytes)
        return self._fernet

    def _key_file_exists(self) -> bool:
        return self._key_path.exists()

    def _read_key_file(self) -> bytes:
        try:
            data = self._key_path.read_bytes()
            return data.strip()
        except OSError as exc:
            raise SecretStorageError(f"Cannot read encryption key: {exc}") from exc

    def _generate_and_save_key(self) -> bytes:
        """Generate a new Fernet key and save to disk."""
        self._ensure_data_dir()
        key = Fernet.generate_key()
        try:
            self._key_path.write_bytes(key)
            # Restrict permissions on Unix
            try:
                os.chmod(self._key_path, 0o600)
            except OSError:
                pass  # Windows doesn't support chmod
            logger.info("Generated new encryption key at %s", self._key_path)
        except OSError as exc:
            raise SecretStorageError(f"Cannot save encryption key: {exc}") from exc
        return key

    def save_api_key(self, api_key: str) -> None:
        """Encrypt and save the API key."""
        if not api_key:
            raise SecretStorageError("Cannot save empty API key")
        self._ensure_data_dir()
        fernet = self._get_fernet()
        encrypted = fernet.encrypt(api_key.encode("utf-8"))
        try:
            self._secret_path.write_bytes(encrypted)
            try:
                os.chmod(self._secret_path, 0o600)
            except OSError:
                pass
            logger.info("API key encrypted and saved")
        except OSError as exc:
            raise SecretStorageError(f"Cannot save encrypted key: {exc}") from exc

    def load_api_key(self) -> str | None:
        """Decrypt and return the stored API key, or None if not found."""
        if not self._secret_path.exists():
            return None
        fernet = self._get_fernet()
        try:
            encrypted = self._secret_path.read_bytes()
            decrypted = fernet.decrypt(encrypted)
            return decrypted.decode("utf-8")
        except InvalidToken:
            logger.error("Failed to decrypt API key — key file may have changed")
            return None
        except OSError as exc:
            logger.error("Cannot read encrypted secret: %s", exc)
            return None

    def clear_api_key(self) -> bool:
        """Remove the stored API key file."""
        if self._secret_path.exists():
            try:
                self._secret_path.unlink()
                logger.info("API key cleared")
                return True
            except OSError as exc:
                logger.error("Cannot clear API key: %s", exc)
                return False
        return True

    def has_api_key(self) -> bool:
        """Check if an encrypted API key exists on disk."""
        return self._secret_path.exists()


# Module-level singleton
_secret_service: SecretStorageService | None = None


def get_secret_service() -> SecretStorageService:
    """Return the singleton SecretStorageService."""
    global _secret_service
    if _secret_service is None:
        master_key = os.environ.get("CONFIG_MASTER_KEY") or None
        secret_path = os.environ.get("RUNTIME_SECRET_PATH")
        key_path = os.environ.get("SECRET_KEY_PATH")
        _secret_service = SecretStorageService(
            secret_path=Path(secret_path) if secret_path else None,
            key_path=Path(key_path) if key_path else None,
            master_key=master_key,
        )
    return _secret_service
