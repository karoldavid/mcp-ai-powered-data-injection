"""Database engine and session factory setup.

Uses synchronous SQLAlchemy with psycopg driver.
"""
from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import get_database_url

DB_URL = get_database_url()

# future=True for SQLAlchemy 2.0 style usage.
engine = create_engine(DB_URL, future=True)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
    future=True,
)

def get_db():
    """FastAPI dependency that provides a DB session and ensures cleanup."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

__all__ = ["engine", "SessionLocal", "get_db"]
