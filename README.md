# MCP AI-Powered Data Injection

Minimal FastAPI service exposing MCP-style REST endpoints for inserting and summarizing task data into PostgreSQL. Built for AI agent experimentation.

## Capabilities (Now)

- Health check (GET /mcp/health)
- Task schema exposure (GET /mcp/schema/tasks)
- Bulk insert tasks (POST /mcp/tasks)
- Deterministic synthetic generation (POST /mcp/tasks/generate)
- Aggregate summary (GET /mcp/tasks/summary)
- Help / endpoint metadata (GET /mcp/help)
- MCP stdio proxy server exposing these endpoints as Model Context Protocol tools (python `mcp_server_http.py`).

## Fast Start (Docker Only)

```bash
git clone <repo-url>
cd mcp-ai-powered-data-injection
docker-compose up -d --build
# Wait for postgres healthy then app available at http://localhost:8000
# (Optional) MCP proxy container will also start (service name: mcp)
docker-compose logs -f mcp
```

Check health:

```bash
curl -s localhost:8000/mcp/health
```

## Endpoints Cheat Sheet

| Method | Path                | Purpose                                                                 |
| ------ | ------------------- | ----------------------------------------------------------------------- |
| GET    | /mcp/health         | Service status                                                          |
| GET    | /mcp/schema/tasks   | JSON Schema + allowed enums                                             |
| POST   | /mcp/tasks          | Bulk create tasks (array)                                               |
| POST   | /mcp/tasks/generate | Deterministic synthetic tasks                                           |
| GET    | /mcp/tasks/summary  | Aggregated counts & stats                                               |
| GET    | /mcp/help           | Self-describing metadata                                                |
| STDIO  | MCP tools           | ping,get_health,get_schema,get_summary,insert_tasks,generate_tasks,help |

### Example Insert

```bash
curl -X POST localhost:8000/mcp/tasks \
  -H 'Content-Type: application/json' \
  -d '[{"title":"Example","status":"pending","priority":"medium"}]'
```

### Example Summary

### Example Deterministic Generation (defaults to 50 tasks)

```bash
curl -s -X POST localhost:8000/mcp/tasks/generate \
  -H 'Content-Type: application/json' \
  -d '{}' | jq
```

Custom count + tags:

```bash
curl -s -X POST localhost:8000/mcp/tasks/generate \
  -H 'Content-Type: application/json' \
  -d '{"count":15, "tags":["synthetic","demo"]}' | jq
```

Then re-check summary:

```bash
curl -s localhost:8000/mcp/tasks/summary | jq
```

```bash
curl -s localhost:8000/mcp/tasks/summary | jq
```

## Local Dev (Optional, without Docker app container)

````bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
docker-compose up -d postgres   # if only DB needed
uvicorn app.main:app --reload

### Run MCP proxy locally (outside docker)

```bash
export MCP_API_BASE=http://localhost:8000
python mcp_server_http.py
````

### Claude Desktop Integration

Add to your Claude config file (e.g. `~/Library/Application Support/Claude/claude_desktop_config.json` on macOS). Adjust absolute path to the script:

```jsonc
{
  "mcpServers": {
    "tasks": {
      "command": "python",
      "args": ["/ABS/PATH/TO/repo/mcp_server_http.py"],
      "env": { "MCP_API_BASE": "http://localhost:8000" }
    }
  }
}
```

On launch Claude will discover tools (`list_tools`), then you can ask it for e.g.:

- "Call the generate_tasks MCP tool to create 10 tasks tagged demo"
- "Insert these tasks via insert_tasks" (paste array)
- "Fetch the task schema"
- "Summarize current tasks using get_summary"

### Available MCP Tools (stdio server)

| Tool Name      | Purpose                            | Arguments                             |
| -------------- | ---------------------------------- | ------------------------------------- |
| ping           | Basic server health                | none                                  |
| get_health     | REST health via /mcp/health        | none                                  |
| get_schema     | Task creation JSON Schema          | none                                  |
| get_summary    | Aggregated statistics              | none                                  |
| insert_tasks   | Bulk insert tasks                  | tasks: array[TaskCreate]              |
| generate_tasks | Deterministic synthetic generation | count?: int (1-1000), tags?: string[] |
| help           | Returns endpoint metadata          | none                                  |

Arguments are validated lightly; for full field definitions call `get_schema` first.

```

Adjust DB via env (defaults align with compose app service):

```

TASK_DB_HOST=localhost
TASK_DB_PORT=5433
TASK_DB_NAME=task_manager
TASK_DB_USER=task_user
TASK_DB_PASSWORD=task_password

````

## Stopping

```bash
docker-compose down            # keep data
docker-compose down -v         # delete data volume
````

## Next Planned Enhancements

1. Random / seeded generation mode (optional randomness)
2. AI agent integration workflow & prompt examples

- Expand README with multi-turn usage transcripts

3. Logging & request IDs
4. Test suite (pytest) & lightweight performance check
5. Documentation of 1000-record insertion run
6. Optional JSON content type responses in MCP (structured return objects instead of plain text)

## Tech Stack

FastAPI, SQLAlchemy 2.x, psycopg3, PostgreSQL 15, Docker Compose.

KISS Principles: few dependencies, explicit endpoints, minimal layers, env-driven config.

Security Note (Dev Environment): Database credentials are baked as environment variables for convenience. For production, move secrets to compose `.env` files or secret managers.
