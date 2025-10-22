"""FastAPI application skeleton for MCP server.

Provides health endpoint and stub MCP endpoints returning 501 Not Implemented
until functionality is added.
"""
from __future__ import annotations

from fastapi import FastAPI, HTTPException, Depends, status
from sqlalchemy.orm import Session

from app.schemas import (
    get_task_create_json_schema,
    TaskSchemaResponse,
    STATUS_VALUES,
    PRIORITY_VALUES,
    TaskCreate,
    TaskSummaryResponse,
    GenerationRequest,
    GenerationResponse,
    MAX_GENERATE_COUNT,
)
from app.database import get_db
from app.models import Task
from app.generation import build_deterministic_tasks
from typing import List

app = FastAPI(title="MCP Task Data Injection Server", version="0.1.0")

@app.get("/mcp/health")
def health():
    return {"status": "ok"}

@app.get("/mcp/schema/tasks", response_model=TaskSchemaResponse)
def get_task_schema():
    """Return JSON Schema for task creation plus enumerations.

    Provides agent with precise field definitions for insertion.
    """
    schema = get_task_create_json_schema()
    return TaskSchemaResponse(
        description="Schema for creating Task records. Use status and priority values shown.",
        task_create_schema=schema,
        status_values=STATUS_VALUES,
        priority_values=PRIORITY_VALUES,
    )

@app.post("/mcp/tasks")
def insert_tasks(tasks: List[TaskCreate], db: Session = Depends(get_db)):
    """Bulk insert tasks (abort entire batch on first error).

    Returns summary with inserted count and sample IDs.
    """
    if not tasks:
        return {"inserted_count": 0, "sample_ids": [], "detail": "No tasks provided"}

    # Basic status/priority validation (optional - DB will enforce constraints but early check helps)
    for t in tasks:
        if t.status not in STATUS_VALUES:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid status: {t.status}")
        if t.priority not in PRIORITY_VALUES:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid priority: {t.priority}")

    task_objs = []
    for t in tasks:
        task_obj = Task(
            title=t.title,
            description=t.description,
            status=t.status,
            priority=t.priority,
            due_date=t.due_date,
            assigned_to=t.assigned_to,
            tags=t.tags,
        )
        task_objs.append(task_obj)

    try:
        db.add_all(task_objs)
        db.commit()
    except Exception as e:  # Abort batch
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Insertion failed: {e}")

    # Refresh to access generated fields
    for obj in task_objs[:10]:  # only need a few for sample IDs
        db.refresh(obj)

    sample_ids = [str(obj.id) for obj in task_objs[:10] if obj.id]
    return {
        "inserted_count": len(task_objs),
        "sample_ids": sample_ids,
    }

@app.get("/mcp/tasks/summary", response_model=TaskSummaryResponse)
def tasks_summary(db: Session = Depends(get_db)):
    """Return aggregate statistics across tasks."""
    from sqlalchemy import func

    total = db.query(func.count(Task.id)).scalar() or 0

    status_rows = db.query(Task.status, func.count(Task.id)).group_by(Task.status).all()
    status_counts = {row[0]: row[1] for row in status_rows}

    priority_rows = db.query(Task.priority, func.count(Task.id)).group_by(Task.priority).all()
    priority_counts = {row[0]: row[1] for row in priority_rows}

    with_due_date = (
        db.query(func.count(Task.id)).filter(Task.due_date.is_not(None)).scalar() or 0
    )

    # Overdue: due_date < now AND status not completed/cancelled
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc)
    overdue = (
        db.query(func.count(Task.id))
        .filter(Task.due_date.is_not(None))
        .filter(Task.due_date < now)
        .filter(~Task.status.in_(["completed", "cancelled"]))
        .scalar()
        or 0
    )

    created_bounds = db.query(func.min(Task.created_at), func.max(Task.created_at)).one()
    earliest_created_at, latest_created_at = created_bounds

    return TaskSummaryResponse(
        total_tasks=total,
        status_counts=status_counts,
        priority_counts=priority_counts,
        with_due_date=with_due_date,
        overdue=overdue,
        earliest_created_at=earliest_created_at,
        latest_created_at=latest_created_at,
    )

@app.get("/mcp/help")
def help_endpoint():
    """Return description of available MCP-style endpoints and usage guidance."""
    return {
        "endpoints": {
            "/mcp/health": "Service health check.",
            "/mcp/schema/tasks": "Retrieve JSON schema and allowed enumerations for tasks.",
            "/mcp/tasks": {
                "method": "POST",
                "description": "Bulk insert tasks (array of TaskCreate objects).",
                "request_model": "TaskCreate[]",
                "response": {"inserted_count": "int", "sample_ids": "List[str]"},
            },
            "/mcp/tasks/summary": "Aggregate statistics about tasks (counts by status/priority, overdue, etc.)",
            "/mcp/help": "This help description of endpoints.",
        },
        "notes": [
            "All timestamps should be ISO 8601 with timezone (e.g., 2025-10-21T12:34:56Z).",
            "status must be one of: " + ", ".join(STATUS_VALUES),
            "priority must be one of: " + ", ".join(PRIORITY_VALUES),
            "Batch insertion aborts the entire batch on the first error.",
        ],
    }


@app.post("/mcp/tasks/generate", response_model=GenerationResponse)
def generate_tasks_ep(req: GenerationRequest, db: Session = Depends(get_db)):
    """Generate deterministic synthetic tasks and insert them.

    KISS: only deterministic mode for now. Uses direct ORM insertion (no reuse of /mcp/tasks JSON path).
    """
    if req.count > MAX_GENERATE_COUNT:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"count exceeds max {MAX_GENERATE_COUNT}")

    task_creates = build_deterministic_tasks(req.count, base_tags=req.tags)
    if not task_creates:
        return GenerationResponse(
            requested_count=req.count,
            inserted_count=0,
            sample_ids=[],
            status_distribution={},
            priority_distribution={},
        )

    task_objs = [
        Task(
            title=t.title,
            description=t.description,
            status=t.status,
            priority=t.priority,
            due_date=t.due_date,
            assigned_to=t.assigned_to,
            tags=t.tags,
        )
        for t in task_creates
    ]

    try:
        db.add_all(task_objs)
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Insertion failed: {e}")

    # Refresh a few for IDs
    for obj in task_objs[:10]:
        db.refresh(obj)

    # Distribution (we already know deterministic cycling but compute from objects for accuracy)
    from collections import Counter

    status_dist = Counter(o.status for o in task_objs)
    priority_dist = Counter(o.priority for o in task_objs)

    sample_ids = [str(o.id) for o in task_objs[:10] if o.id]

    return GenerationResponse(
        requested_count=req.count,
        inserted_count=len(task_objs),
        sample_ids=sample_ids,
        status_distribution=dict(status_dist),
        priority_distribution=dict(priority_dist),
    )
