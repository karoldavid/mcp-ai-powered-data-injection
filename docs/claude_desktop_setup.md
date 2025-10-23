# Claude Desktop + MCP Task Server

## 1. Overview

Goal: Run Task DB + FastAPI app with Docker + MCP stdio server locally and use Claude Desktop tools.

Components:

- Postgres (tasks DB)
- FastAPI app (`app.main`) exposing `/mcp/*` endpoints
- MCP stdio server (`mcp_server_http.py`) bridging endpoints to Claude tools

## 2. Prerequisites

- macOS with Docker (optional if you use local Postgres) and Python 3.11+
- Claude Desktop installed
- `git clone` of this repo

## 3. Start Services

```zsh
docker-compose up -d --build
```

```zsh
create/activate venv
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Start MCP Stdio Server (host mode)

```zsh
source .venv/bin/activate
python mcp_server_http.py
```

## 5. Claude Desktop Configuration

Example Claude Desktop mcp server definition:

```json
{
  "mcpServers": {
    "tasks": {
      "command": "/Users/youruser/git/private/mcp-ai-powered-data-injection/scripts/run_mcp.sh",
      "args": [],
      "env": {
        "MCP_API_BASE": "http://localhost:8000",
        "MCP_HTTP_TIMEOUT": "30"
      }
    }
  }
}
```

Script `scripts/run_mcp.sh` should activate venv (if present) then exec python:

```zsh
#!/usr/bin/env zsh
cd "$(dirname "$0")/.." || exit 1
if [ -f .venv/bin/activate ]; then
  source .venv/bin/activate
fi
exec python mcp_server_http.py
```

Adjust paths for your user. Restart Claude after editing its config.

## 6. Test Your Setup

Core MCP tools: `get_health`, `get_schema`, `insert_tasks`, `get_summary`, `get_help`

### Step 1: Check Health

**Prompt:** `Use get_health and show me output.`

- Expected: status "ok", database connected, task count
- Manual verify: `curl -s http://localhost:8000/mcp/health | jq`

### Step 2: Learn Schema

**Prompt:** `Call get_schema and summarize required fields and allowed enum values.`

- Required: `title` only
- Status: `pending`, `in_progress`, `completed`, `cancelled`, `on_hold`
- Priority: `low`, `medium`, `high`, `urgent`
- Manual verify: `curl -s http://localhost:8000/mcp/schema/tasks | jq`

### Step 3: Insert Test Tasks

**Prompt:** `Use insert_tasks with tasks = [{"title": "Test task", "status": "pending", "priority": "medium"}]`

- Expected: Success + task IDs returned
- Manual verify: `curl -s -X POST http://localhost:8000/mcp/tasks -H 'Content-Type: application/json' -d '[{"title":"Test task","status":"pending","priority":"medium"}]' | jq`

### Step 4: Check Summary

**Prompt:** `Use get_summary and report total task count, status distribution, overdue count.`

- Expected: Increased task count + status/priority distributions
- Manual verify: `curl -s http://localhost:8000/mcp/tasks/summary | jq`

### Payload Examples

Insert two tasks (Claude tool or curl):

```json
[
  {
    "title": "First MCP test",
    "description": "Inserted via Claude",
    "status": "pending",
    "priority": "medium",
    "due_date": "2025-11-01T10:00:00Z",
    "assigned_to": "claude",
    "tags": ["demo", "claude"]
  },
  {
    "title": "Second MCP test",
    "description": "Varied status",
    "status": "in_progress",
    "priority": "high",
    "due_date": "2025-10-15T09:00:00Z",
    "assigned_to": "claude",
    "tags": ["demo", "variety"]
  }
]
```

Curl insertion:

```zsh
curl -s -X POST http://localhost:8000/mcp/tasks \
  -H 'Content-Type: application/json' \
  -d '[{"title":"First MCP test","status":"pending","priority":"medium"},{"title":"Second MCP test","status":"in_progress","priority":"high"}]' | jq
```

Generate 10 tasks:

```zsh
curl -s -X POST http://localhost:8000/mcp/tasks/generate \
  -H 'Content-Type: application/json' \
  -d '{"count":10,"tags":["seed","demo"]}' | jq
```

Invalid status example:

```zsh
curl -s -X POST http://localhost:8000/mcp/tasks \
  -H 'Content-Type: application/json' \
  -d '[{"title":"Bad","status":"bogus","priority":"low"}]' | jq
```

Check summary anytime:

```zsh
curl -s http://localhost:8000/mcp/tasks/summary | jq
```

## 7. Direct DB Peek (optional)

```zsh
PGPASSWORD=task_password psql -h localhost -p 5433 -U task_user -d task_manager -c "SELECT id,title,status,priority FROM tasks ORDER BY created_at DESC LIMIT 5;"
```

## 8. Cleanup

```zsh
docker compose down -v  # remove containers + volumes
# OR just delete tasks:
PGPASSWORD=task_password psql -h localhost -p 5433 -U task_user -d task_manager -c "DELETE FROM tasks;"
```

## 10. Minimal Flow Recap

1. Start DB + app.
2. Start MCP server.
3. Configure Claude server entry.
4. Run prompts in order: health -> schema -> help -> insert -> summary -> generate -> summary -> error test.
5. Verify with curl.
