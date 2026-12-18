"""Settings read from the environment (and from .env, if present)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    catalog_path: Path
    db_path: Path
    embedder: str
    admin_password: str


def load_settings() -> Settings:
    load_dotenv(ROOT / ".env")
    return Settings(
        catalog_path=Path(os.getenv("CONCIERGE_CATALOG", ROOT / "data" / "studio_catalog.md")),
        db_path=Path(os.getenv("CONCIERGE_DB", ROOT / "db" / "leads.db")),
        embedder=os.getenv("CONCIERGE_EMBEDDER", "minilm"),
        admin_password=os.getenv("CONCIERGE_ADMIN_PASSWORD", ""),
    )
