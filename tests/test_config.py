# tests/test_config.py
"""Tests for Config class."""
import os
import pytest
from docling_extract.config import Config


class TestConfig:
    def test_defaults(self, monkeypatch):
        """Test default values when env vars are not set."""
        monkeypatch.delenv("DOCRING_SERVER_URL", raising=False)
        monkeypatch.delenv("DOCRING_SERVER_TIMEOUT", raising=False)
        monkeypatch.delenv("DOCRING_MAX_WORKERS", raising=False)
        monkeypatch.delenv("DOCRING_MAX_RETRIES", raising=False)
        monkeypatch.delenv("DOCRING_RETRY_BACKOFF_BASE", raising=False)
        monkeypatch.delenv("DOCRING_RETRY_MAX_DELAY", raising=False)

        config = Config()

        assert config.server_url == "http://127.0.0.1:5001"
        assert config.server_timeout == 600
        assert config.max_workers == 3
        assert config.max_retries == 3
        assert config.retry_backoff_base == 2
        assert config.retry_max_delay == 30

    def test_env_override(self, monkeypatch):
        """Test env var overrides."""
        monkeypatch.setenv("DOCRING_SERVER_URL", "http://localhost:9000")
        monkeypatch.setenv("DOCRING_SERVER_TIMEOUT", "300")
        monkeypatch.setenv("DOCRING_MAX_WORKERS", "10")
        monkeypatch.setenv("DOCRING_MAX_RETRIES", "5")
        monkeypatch.setenv("DOCRING_RETRY_BACKOFF_BASE", "3")
        monkeypatch.setenv("DOCRING_RETRY_MAX_DELAY", "60")

        config = Config()

        assert config.server_url == "http://localhost:9000"
        assert config.server_timeout == 300
        assert config.max_workers == 10
        assert config.max_retries == 5
        assert config.retry_backoff_base == 3
        assert config.retry_max_delay == 60
