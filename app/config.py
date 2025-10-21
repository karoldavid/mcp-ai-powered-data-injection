"""Application configuration for database access.

Provides environment-driven settings and a helper to construct the SQLAlchemy
connection URL. Keeps logic minimal for early MVP.
"""
from __future__ import annotations

import os
from functools import lru_cache
from typing import Optional

# Environment variable names
ENV_DB_HOST = "TASK_DB_HOST"
ENV_DB_PORT = "TASK_DB_PORT"
ENV_DB_NAME = "TASK_DB_NAME"
ENV_DB_USER = "TASK_DB_USER"
ENV_DB_PASSWORD = "TASK_DB_PASSWORD"

# Defaults matching docker-compose service
DEFAULT_DB_HOST = "localhost"
DEFAULT_DB_PORT = 5433
DEFAULT_DB_NAME = "task_manager"
DEFAULT_DB_USER = "task_user"
DEFAULT_DB_PASSWORD = "task_password"

@lru_cache(maxsize=1)
def get_settings() -> dict:
    """Return settings dict (cached) resolved from environment with defaults."""
    return {
        "host": os.getenv(ENV_DB_HOST, DEFAULT_DB_HOST),
        "port": int(os.getenv(ENV_DB_PORT, str(DEFAULT_DB_PORT))),
        "dbname": os.getenv(ENV_DB_NAME, DEFAULT_DB_NAME),
        "user": os.getenv(ENV_DB_USER, DEFAULT_DB_USER),
        "password": os.getenv(ENV_DB_PASSWORD, DEFAULT_DB_PASSWORD),
    }


def get_database_url(settings: Optional[dict] = None) -> str:
    """Construct SQLAlchemy DB URL for psycopg driver.

    postgresql+psycopg://user:password@host:port/dbname
    """
    if settings is None:
        settings = get_settings()
    user = settings["user"]
    password = settings["password"]
    host = settings["host"]
    port = settings["port"]
    dbname = settings["dbname"]
    return f"postgresql+psycopg://{user}:{password}@{host}:{port}/{dbname}"

__all__ = [
    "get_settings",
    "get_database_url",
]
