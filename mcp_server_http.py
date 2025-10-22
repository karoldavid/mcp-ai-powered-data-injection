"""Minimal HTTP-proxy Model Context Protocol (MCP) server.

Initial increment exposes only two tools:
  - ping        : simple health check returning {"status":"ok"}
  - get_schema  : fetches /mcp/schema/tasks from the existing FastAPI service

Design goals (incremental, KISS):
  * Keep existing REST API fully curl-able (this server does NOT reimplement logic yet)
  * Provide MCP tool discovery so an AI agent (e.g. Claude) can introspect schema
  * Limit scope now; additional tools (insert_tasks, get_summary) will be added in next steps

Run (example):
  python mcp_server_http.py

Claude Desktop config snippet (adjust absolute path):
  {
    "mcpServers": {
      "tasks": {
        "command": "python",
        "args": ["/ABS/PATH/TO/mcp_server_http.py"],
        "env": {"MCP_API_BASE": "http://localhost:8000"}
      }
    }
  }

Environment variables:
  MCP_API_BASE  (default: http://localhost:8000)  Base URL of existing FastAPI service.

Future increments (already planned):
  * insert_tasks tool (POST /mcp/tasks)
  * get_summary tool (GET /mcp/tasks/summary)
  * Optional generate_tasks tool (POST /mcp/tasks/generate)
  * Structured JSON returns instead of plain TextContent.
"""

from __future__ import annotations

import os
import json
import asyncio
import httpx

# Attempt to import official MCP Python library; provide graceful fallback if unavailable.
try:  # pragma: no cover - defensive import
  from mcp.server import Server
  from mcp.server.stdio import stdio_server
  from mcp.types import Tool, TextContent
  HAVE_MCP_LIB = True
except ImportError:  # Library not installed yet.
  HAVE_MCP_LIB = False

  class Tool(dict):  # Minimal placeholder so list_tools return shape still JSON-serializable
    def __init__(self, name: str, description: str, input_schema: dict):
      super().__init__(name=name, description=description, input_schema=input_schema)

  class TextContent(dict):  # Placeholder for MCP content structure
    def __init__(self, type: str, text: str):  # noqa: A002 (matching original signature for clarity)
      super().__init__(type=type, text=text)

  class Server:  # Extremely small stub to allow script execution & introspection
    def __init__(self, name: str):
      self.name = name

    def list_tools(self):  # Decorator mimic
      def decorator(func):
        self._list_tools = func
        return func
      return decorator

    def call_tool(self):  # Decorator mimic
      def decorator(func):
        self._call_tool = func
        return func
      return decorator

  class _FallbackStdio:
    async def __aenter__(self):
      # Provide dummy reader/writer (None) to avoid crashes; agent integration will fail gracefully.
      return None, None

    async def __aexit__(self, exc_type, exc, tb):
      return False

  def stdio_server():  # Fallback returning async context manager object
    return _FallbackStdio()


API_BASE = os.getenv("MCP_API_BASE", "http://localhost:8000")

server = Server("task-mcp-http-proxy")


@server.list_tools()
async def list_tools():
  """Advertise currently available tools to the MCP client.

  Keeping schemas intentionally concise (KISS). For detailed per-field validation
  agents can call get_schema first and derive required properties & enums.
  """
  return [
    Tool(
      name="ping",
      description="Simple MCP server health check (internal only).",
      input_schema={"type": "object", "properties": {}, "additionalProperties": False},
    ),
    Tool(
      name="get_health",
      description="Fetch application health from /mcp/health (alias of ping but via REST).",
      input_schema={"type": "object", "properties": {}, "additionalProperties": False},
    ),
    Tool(
      name="get_schema",
      description="Fetch JSON schema for task creation from /mcp/schema/tasks.",
      input_schema={"type": "object", "properties": {}, "additionalProperties": False},
    ),
    Tool(
      name="get_summary",
      description="Fetch task summary statistics from /mcp/tasks/summary.",
      input_schema={"type": "object", "properties": {}, "additionalProperties": False},
    ),
    Tool(
      name="insert_tasks",
      description="Bulk insert tasks. Arguments: tasks -> array of TaskCreate objects (see get_schema).",
      input_schema={
        "type": "object",
        "properties": {
          "tasks": {
            "type": "array",
            "items": {"type": "object"},  # Detailed shape available via get_schema
            "minItems": 1,
          }
        },
        "required": ["tasks"],
        "additionalProperties": False,
      },
    ),
    Tool(
      name="generate_tasks",
      description="Deterministically generate and insert N synthetic tasks (count 1-1000). Args: count?, tags?",
      input_schema={
        "type": "object",
        "properties": {
          "count": {"type": "integer", "minimum": 1, "maximum": 1000},
          "tags": {"type": "array", "items": {"type": "string"}},
        },
        "additionalProperties": False,
      },
    ),
    Tool(
      name="help",
      description="Return help + endpoint descriptions (GET /mcp/help).",
      input_schema={"type": "object", "properties": {}, "additionalProperties": False},
    ),
  ]


async def _pretty_text(resp: httpx.Response) -> str:
    """Return formatted text (pretty JSON if applicable)."""
    ctype = resp.headers.get("content-type", "")
    if "application/json" in ctype:
        try:
            data = resp.json()
            return json.dumps(data, ensure_ascii=False, indent=2)
        except Exception:
            return resp.text
    return resp.text


async def _http_get(path: str) -> TextContent:
  """Helper to perform GET request to API_BASE + path and wrap response."""
  async with httpx.AsyncClient(timeout=30.0) as client:
    try:
      r = await client.get(f"{API_BASE}{path}")
    except Exception as e:
      return TextContent(type="text", text=f"Network error GET {path}: {e}")
  body = await _pretty_text(r)
  if r.status_code >= 400:
    return TextContent(type="text", text=f"HTTP {r.status_code} error on {path}:\n{body}")
  return TextContent(type="text", text=body)


async def _http_post(path: str, json_body: dict | list) -> TextContent:
  """Helper to perform POST request and wrap response."""
  async with httpx.AsyncClient(timeout=60.0) as client:
    try:
      r = await client.post(f"{API_BASE}{path}", json=json_body)
    except Exception as e:
      return TextContent(type="text", text=f"Network error POST {path}: {e}")
  body = await _pretty_text(r)
  if r.status_code >= 400:
    return TextContent(type="text", text=f"HTTP {r.status_code} error on {path}:\n{body}")
  return TextContent(type="text", text=body)


@server.call_tool()
async def call_tool(name: str, arguments: dict):  # noqa: D401 - MCP entrypoint
    if not HAVE_MCP_LIB:
        # Provide clear guidance to user/agent that full MCP functionality is not active.
        if name == "ping":
            return [TextContent(type="text", text=json.dumps({"status": "degraded", "detail": "MCP library missing"}))]
        if name in ("get_health", "get_schema", "get_summary", "help", "insert_tasks", "generate_tasks"):
            return [TextContent(type="text", text="MCP library not installed; tool unavailable.")]
        return [TextContent(type="text", text="MCP library not installed; unknown tool.")]

    if name == "ping":
        return [TextContent(type="text", text=json.dumps({"status": "ok"}))]

    if name == "get_health":
        return [await _http_get("/mcp/health")]

    if name == "get_schema":
        return [await _http_get("/mcp/schema/tasks")]

    if name == "get_summary":
        return [await _http_get("/mcp/tasks/summary")]

    if name == "help":
        return [await _http_get("/mcp/help")]

    if name == "insert_tasks":
        tasks = arguments.get("tasks")
        if not isinstance(tasks, list) or len(tasks) == 0:
            return [TextContent(type="text", text="Validation error: 'tasks' must be a non-empty array.")]
        # Optional lightweight field presence hints (do not hard fail missing optional keys)
        for i, t in enumerate(tasks[:5]):  # sample first few for validation
            if not isinstance(t, dict):
                return [TextContent(type="text", text=f"Validation error: task index {i} is not an object.")]
            if "title" not in t:
                return [TextContent(type="text", text=f"Validation error: task index {i} missing 'title'.")]
        return [await _http_post("/mcp/tasks", tasks)]

    if name == "generate_tasks":
        count = arguments.get("count")
        tags = arguments.get("tags")
        payload: dict = {}
        if count is not None:
            if not isinstance(count, int) or count < 1 or count > 1000:
                return [TextContent(type="text", text="Validation error: 'count' must be int 1-1000.")]
            payload["count"] = count
        if tags is not None:
            if not isinstance(tags, list) or not all(isinstance(x, str) for x in tags):
                return [TextContent(type="text", text="Validation error: 'tags' must be array of strings.")]
            payload["tags"] = tags
        return [await _http_post("/mcp/tasks/generate", payload)]

    # Unknown tool fallback
    return [TextContent(type="text", text=f"Unknown tool: {name}")]


async def main():  # pragma: no cover - runtime entry
    async with stdio_server() as (reader, writer):
        if HAVE_MCP_LIB and reader and writer:
            # Determine if current Server.run expects initialization_options parameter.
            import inspect
            run_sig = inspect.signature(server.run)
            params = list(run_sig.parameters.values())
            needs_init_opts = any(p.name == "initialization_options" for p in params)
            if needs_init_opts:
                init_opts = {
                    "serverName": "task-mcp-http-proxy",
                    "description": "HTTP proxy MCP server exposing task management tools",
                }
                await server.run(reader, writer, initialization_options=init_opts)
            else:  # Backward compatibility with older mcp versions
                await server.run(reader, writer)
            # If server.run returns (e.g., client disconnect), keep container alive for reconnect attempts.
            print("[INFO] MCP server run() returned; entering idle keep-alive loop.")
            while True:
                await asyncio.sleep(300)
        else:
            # Degraded mode: inform via stderr & keep process alive until killed.
            print("[WARN] MCP Python library not installed; server running in degraded stub mode.")
            while True:
                await asyncio.sleep(60)


if __name__ == "__main__":  # pragma: no cover
    asyncio.run(main())
