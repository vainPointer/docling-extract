"""Configuration from environment variables only."""
import os


class Config:
    """Configuration from environment variables."""

    def __init__(self):
        # Server settings
        self.server_url = os.getenv("DOCRING_SERVER_URL", "http://127.0.0.1:5001")
        self.server_timeout = int(os.getenv("DOCRING_SERVER_TIMEOUT", "600"))
        self.max_workers = int(os.getenv("DOCRING_MAX_WORKERS", "3"))

        # Retry settings
        self.max_retries = int(os.getenv("DOCRING_MAX_RETRIES", "3"))
        self.retry_backoff_base = int(os.getenv("DOCRING_RETRY_BACKOFF_BASE", "2"))
        self.retry_max_delay = int(os.getenv("DOCRING_RETRY_MAX_DELAY", "30"))
