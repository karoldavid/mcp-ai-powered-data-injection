#!/usr/bin/env python3
"""Model Context Protocol (MCP) server exposing task management API via tools.

Implements a stdio MCP server that proxies FastAPI endpoints under /mcp/*.
Tools provided:
    * get_health    : GET /mcp/health (simple service ping)
    * get_schema    : GET /mcp/schema/tasks
    * insert_tasks  : POST /mcp/tasks (expects array of task objects)
    * get_summary   : GET /mcp/tasks/summary
    * get_help      : GET /mcp/help

Environment variables (first found wins):
    MCP_API_BASE -> Base URL for REST API (docker-compose sets to http://app:8000)
    API_BASE     -> Legacy/alt name

Defaults to "http://localhost:8000" for host development.

Notes:
    * When run inside a container with no stdin client, the server will exit cleanly (code 0).
    * Claude Desktop must spawn this script directly on the host for stdio communication; container usage is for experimentation/logs only.
"""

import asyncio
import httpx
import json
import os
import sys
from typing import Any

import anyio  # For ClosedResourceError handling during graceful shutdown

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

# Resolve API base preference order: MCP_API_BASE > API_BASE > default.
API_BASE = os.getenv("MCP_API_BASE") or os.getenv("API_BASE") or "http://localhost:8000"

app = Server("task-api")


def log(message: str):
    """Write log messages to stderr with unified prefix."""
    print(f"[MCP] {message}", file=sys.stderr, flush=True)


@app.list_tools()
async def list_tools():  # noqa: D401
    log("list_tools called")
    return [
        Tool(
            name="get_health",
            description="Simple health check (GET /mcp/health)",
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
        Tool(
            name="get_schema",
            description="Get the JSON Schema for task creation (GET /mcp/schema/tasks)",
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
        Tool(
            name="insert_tasks",
            description="Insert multiple tasks into the database (POST /mcp/tasks)",
            inputSchema={
                "type": "object",
                "properties": {
                    "tasks": {
                        "type": "array",
                        "description": "Array of task objects; call get_schema for field definitions.",
                        "items": {"type": "object"},
                    }
                },
                "required": ["tasks"],
            },
        ),
        Tool(
            name="get_summary",
            description="Get summary statistics of tasks (GET /mcp/tasks/summary)",
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
        Tool(
            name="get_help",
            description="Get API help documentation (GET /mcp/help)",
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
        Tool(
            name="generate_tasks",
            description="Generate and insert deterministic synthetic tasks (POST /mcp/tasks/generate)",
            inputSchema={
                "type": "object",
                "properties": {
                    "count": {
                        "type": "integer",
                        "minimum": 1,
                        "maximum": 1000,
                        "description": "Number of tasks to generate (1-1000). Default 50 if omitted.",
                    },
                    "tags": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional tags applied to all generated tasks.",
                    },
                },
                "required": [],
            },
        ),
    ]


def _format_json(data: Any) -> str:
    """Return pretty JSON for dict/list, else pass through raw string."""
    if isinstance(data, (dict, list)):
        try:
            return json.dumps(data, indent=2, sort_keys=True)
        except Exception:
            return str(data)
    return str(data)


@app.call_tool()
async def call_tool(name: str, arguments: dict):  # noqa: D401
    log(f"call_tool: {name} with args: {arguments}")

    async with httpx.AsyncClient(
        timeout=float(os.getenv("MCP_HTTP_TIMEOUT", "30"))
    ) as client:
        try:
            if name == "get_health":
                r = await client.get(f"{API_BASE}/mcp/health")
                r.raise_for_status()
                return [TextContent(type="text", text=_format_json(r.json()))]

            if name == "get_schema":
                r = await client.get(f"{API_BASE}/mcp/schema/tasks")
                r.raise_for_status()
                return [TextContent(type="text", text=_format_json(r.json()))]

            if name == "insert_tasks":
                tasks = arguments.get("tasks", [])
                if not isinstance(tasks, list):
                    return [
                        TextContent(
                            type="text", text="Error: 'tasks' must be an array."
                        )
                    ]
                r = await client.post(
                    f"{API_BASE}/mcp/tasks",
                    json=tasks,
                    headers={"Content-Type": "application/json"},
                )
                # FastAPI may return 400 with JSON body describing validation errors.
                if r.status_code >= 400:
                    return [
                        TextContent(
                            type="text",
                            text=f"HTTP {r.status_code}: {_format_json(r.json() if r.headers.get('content-type','').startswith('application/json') else r.text)}",
                        )
                    ]
                return [TextContent(type="text", text=_format_json(r.json()))]

            if name == "get_summary":
                r = await client.get(f"{API_BASE}/mcp/tasks/summary")
                r.raise_for_status()
                return [TextContent(type="text", text=_format_json(r.json()))]

            if name == "get_help":
                r = await client.get(f"{API_BASE}/mcp/help")
                r.raise_for_status()
                return [TextContent(type="text", text=_format_json(r.json()))]

            if name == "generate_tasks":
                # Build request body respecting defaults.
                count = arguments.get("count")
                tags = arguments.get("tags")
                body = {}
                if count is not None:
                    try:
                        body["count"] = int(count)
                    except (TypeError, ValueError):
                        return [
                            TextContent(
                                type="text", text="Error: 'count' must be an integer."
                            )
                        ]
                if tags is not None:
                    if not isinstance(tags, list) or not all(
                        isinstance(t, str) for t in tags
                    ):
                        return [
                            TextContent(
                                type="text",
                                text="Error: 'tags' must be an array of strings.",
                            )
                        ]
                    body["tags"] = tags
                r = await client.post(
                    f"{API_BASE}/mcp/tasks/generate",
                    json=body,
                    headers={"Content-Type": "application/json"},
                )
                if r.status_code >= 400:
                    # Return raw error JSON/text.
                    payload = (
                        r.json()
                        if r.headers.get("content-type", "").startswith(
                            "application/json"
                        )
                        else r.text
                    )
                    return [
                        TextContent(
                            type="text",
                            text=f"HTTP {r.status_code}: {_format_json(payload)}",
                        )
                    ]
                return [TextContent(type="text", text=_format_json(r.json()))]

            return [TextContent(type="text", text=f"Unknown tool: {name}")]

        except httpx.HTTPError as e:  # Network / HTTP status issues
            # Distinguish connection vs HTTP status errors for clearer guidance.
            base_hint = "Check that FastAPI app is running (uvicorn) and MCP_API_BASE is correct."
            hint = base_hint
            if isinstance(e, httpx.ConnectError):
                hint = f"Connection error to {API_BASE}. {base_hint}"
            log(f"HTTP error: {e}")
            return [TextContent(type="text", text=f"HTTP Error: {e}\nHint: {hint}")]
        except Exception as e:  # Any other unexpected exceptions
            log(f"Error: {e}")
            return [TextContent(type="text", text=f"Error: {e}")]


async def main():
    log("Starting MCP server.run; needs_init_opts=True")
    log(f"API_BASE={API_BASE}")
    async with stdio_server() as (read_stream, write_stream):
        log("Server running on stdio")
        # Minimal initialization options; avoid unsupported keyword arguments.
        try:
            await app.run(
                read_stream,
                write_stream,
                app.create_initialization_options(),
            )
        except* anyio.ClosedResourceError:
            # This occurs when stdin closes (e.g., here-doc finishes) while an async
            # tool response task is still attempting to write. Treat as normal EOF
            # instead of surfacing an ExceptionGroup + exit code 1.
            log("ClosedResourceError during shutdown (stdin closed) -> exiting cleanly")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log("Server stopped")
    except Exception as e:
        log(f"Fatal error: {e}")
        raise
