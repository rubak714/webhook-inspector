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

    @classmethod
    def from_env(cls) -> "Settings":
        env = os.environ
        return cls(
            db_path=env.get("WI_DB_PATH", cls.db_path),
            max_body_bytes=int(env.get("WI_MAX_BODY_BYTES", cls.max_body_bytes)),
            max_requests_per_bin=int(env.get("WI_MAX_REQUESTS_PER_BIN", cls.max_requests_per_bin)),
            retention_days=float(env.get("WI_RETENTION_DAYS", cls.retention_days)),
            public_url=env.get("WI_PUBLIC_URL") or None,
        )
