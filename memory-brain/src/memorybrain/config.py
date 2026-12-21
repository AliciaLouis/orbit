"""App settings. Everything is read from environment variables (see .env.example)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    db_path: str = "data/memorybrain.db"
    default_token_budget: int = 1500
    dashboard_port: int = 8765

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            db_path=os.getenv("MEMORYBRAIN_DB", str(Path("data/memorybrain.db"))),
            default_token_budget=int(os.getenv("MEMORYBRAIN_TOKEN_BUDGET", "1500")),
            dashboard_port=int(os.getenv("MEMORYBRAIN_DASHBOARD_PORT", "8765")),
        )
