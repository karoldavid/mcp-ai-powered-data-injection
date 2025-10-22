"""Pydantic schemas for Task objects and schema exposure helper."""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel, Field

STATUS_VALUES = ["pending", "in_progress", "completed", "cancelled", "on_hold"]
PRIORITY_VALUES = ["low", "medium", "high", "urgent"]

# Maximum allowed generated tasks in a single generation request (safety guard)
MAX_GENERATE_COUNT = 1000

class TaskBase(BaseModel):
    title: str = Field(..., max_length=255, description="Short task title")
    description: Optional[str] = Field(None, description="Detailed description")
    status: str = Field(
        "pending",
        description="Current status of the task",
        examples=["pending"],
    )
    priority: str = Field(
        "medium",
        description="Priority level",
        examples=["medium"],
    )
    due_date: Optional[datetime] = Field(
        None, description="Due date (ISO 8601 with timezone)"
    )
    assigned_to: Optional[str] = Field(
        None, description="Assignee username or identifier"
    )
    tags: Optional[List[str]] = Field(
        None, description="List of tags categorizing the task"
    )

    # Basic validation could be added later (custom validators) for status/priority

class TaskCreate(TaskBase):
    pass

class TaskRead(TaskBase):
    id: UUID = Field(..., description="Unique task identifier")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

"""Flattened schema response will no longer use TaskSchemaResponse wrapper.

We keep the model here commented (or could remove entirely) for future reference if
we decide to reintroduce a structured envelope. For now, pure JSON Schema is served.
"""

# (Wrapper removed per flatten decision.)


class TaskSummaryResponse(BaseModel):
    total_tasks: int
    status_counts: dict
    priority_counts: dict
    with_due_date: int
    overdue: int
    earliest_created_at: Optional[datetime] = None
    latest_created_at: Optional[datetime] = None


class GenerationRequest(BaseModel):
    """Request body for deterministic task generation.

    Keeping minimal (count + optional tags) per KISS. Future expansion could add mode or seed.
    """
    count: int = Field(50, ge=1, le=MAX_GENERATE_COUNT, description="Number of synthetic tasks to generate (1-1000). Default 50.")
    tags: Optional[List[str]] = Field(None, description="Optional tags applied uniformly to all generated tasks.")


class GenerationResponse(BaseModel):
    """Response after generating and inserting synthetic tasks."""
    requested_count: int
    inserted_count: int
    sample_ids: List[str] = Field(default_factory=list, description="Sample of generated task IDs (first few).")
    status_distribution: dict
    priority_distribution: dict


def get_task_create_json_schema() -> dict:
    """Return the JSON Schema for TaskCreate model."""
    schema = TaskCreate.model_json_schema()
    # Inject enum constraints so validation can rely solely on the schema.
    try:
        props = schema.get("properties", {})
        if "status" in props:
            props["status"]["enum"] = STATUS_VALUES
        if "priority" in props:
            props["priority"]["enum"] = PRIORITY_VALUES
    except Exception:
        # KISS: silently ignore unexpected structure
        pass
    return schema

__all__ = [
    "TaskCreate",
    "TaskRead",
    # Wrapper removed: "TaskSchemaResponse",
    "TaskSummaryResponse",
    "get_task_create_json_schema",
    "STATUS_VALUES",
    "PRIORITY_VALUES",
    "MAX_GENERATE_COUNT",
    "GenerationRequest",
    "GenerationResponse",
]
