"""Settings, read from environment variables."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    db_path: str = "webhooks.db"
    max_body_bytes: int = 1_000_000
    max_requests_per_bin: int = 500
    retention_days: float = 7
    # Set this when the app sits behind a proxy or tunnel, e.g. https://hooks.example.com
    public_url: str | None = None
    # With a password, only people who know it can create inspectors.
    password: str | None = None

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            db_path=os.environ.get("WI_DB_PATH", cls.db_path),
            public_url=os.environ.get("WI_PUBLIC_URL"),
            password=os.environ.get("WI_PASSWORD") or None,
        )
