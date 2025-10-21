"""SQLAlchemy ORM models.

Defines the Task model mapped to the existing PostgreSQL 'tasks' table.
Constraints (status/priority checks, trigger) already exist at the DB layer from the init SQL.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict

from sqlalchemy import Column, String, Text, TIMESTAMP, func, text
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class Task(Base):
    __tablename__ = "tasks"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        nullable=False,
        server_default=text("uuid_generate_v4()"),
    )
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String(50), nullable=False, server_default="pending")
    priority = Column(String(20), nullable=True, server_default="medium")
    due_date = Column(TIMESTAMP(timezone=True), nullable=True)
    created_at = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
    assigned_to = Column(String(100), nullable=True)
    tags = Column(ARRAY(Text), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover - convenience only
        return (
            f"<Task id={self.id} title={self.title!r} status={self.status} priority={self.priority}>"
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id) if self.id else None,
            "title": self.title,
            "description": self.description,
            "status": self.status,
            "priority": self.priority,
            "due_date": self.due_date.isoformat() if self.due_date else None,
            "created_at": self.created_at.isoformat() if isinstance(self.created_at, datetime) else None,
            "updated_at": self.updated_at.isoformat() if isinstance(self.updated_at, datetime) else None,
            "assigned_to": self.assigned_to,
            "tags": self.tags,
        }

__all__ = ["Base", "Task"]
