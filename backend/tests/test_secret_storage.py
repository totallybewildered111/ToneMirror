"""Tests for secret storage service (Fernet encryption)."""

import pytest
from pathlib import Path

from app.services.secret_storage_service import SecretStorageService, SecretStorageError


@pytest.fixture
def secret_dir(tmp_path):
    return tmp_path


@pytest.fixture
def secret_service(secret_dir):
    return SecretStorageService(
        secret_path=secret_dir / "secret.bin",
        key_path=secret_dir / ".secret_key",
    )


class TestSecretStorage:
    def test_save_and_load_api_key(self, secret_service):
        secret_service.save_api_key("sk-test-1234567890")
        loaded = secret_service.load_api_key()
        assert loaded == "sk-test-1234567890"

    def test_has_api_key_false_initially(self, secret_service):
        assert secret_service.has_api_key() is False

    def test_has_api_key_true_after_save(self, secret_service):
        secret_service.save_api_key("sk-test")
        assert secret_service.has_api_key() is True

    def test_clear_api_key(self, secret_service):
        secret_service.save_api_key("sk-test")
        assert secret_service.has_api_key()
        result = secret_service.clear_api_key()
        assert result is True
        assert not secret_service.has_api_key()
        assert secret_service.load_api_key() is None

    def test_clear_nonexistent_key(self, secret_service):
        result = secret_service.clear_api_key()
        assert result is True

    def test_save_empty_key_raises(self, secret_service):
        with pytest.raises(SecretStorageError):
            secret_service.save_api_key("")

    def test_wrong_key_cannot_decrypt(self, secret_service, secret_dir):
        secret_service.save_api_key("sk-original")
        # Create a new service with a different master key
        other = SecretStorageService(
            secret_path=secret_dir / "secret.bin",
            key_path=secret_dir / "other_key",
        )
        # The key file doesn't exist for other, so it generates a new one
        result = other.load_api_key()
        assert result is None  # Decryption should fail

    def test_key_not_plaintext_on_disk(self, secret_service, secret_dir):
        secret_service.save_api_key("sk-my-secret-key-12345")
        # The secret file should not contain the plaintext key
        secret_content = (secret_dir / "secret.bin").read_bytes()
        assert b"sk-my-secret-key-12345" not in secret_content

    def test_api_key_not_in_logs(self, secret_service, caplog):
        import logging
        caplog.set_level(logging.DEBUG)
        secret_service.save_api_key("sk-super-secret-key")
        loaded = secret_service.load_api_key()
        assert loaded == "sk-super-secret-key"
        # Check that the key doesn't appear in log records
        for record in caplog.records:
            assert "sk-super-secret-key" not in record.getMessage()

    def test_overwrite_key(self, secret_service):
        secret_service.save_api_key("sk-first")
        secret_service.save_api_key("sk-second")
        loaded = secret_service.load_api_key()
        assert loaded == "sk-second"
