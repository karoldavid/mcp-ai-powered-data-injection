# MCP AI-Powered Data Injection

Minimal FastAPI service exposing MCP-style REST endpoints for inserting and summarizing task data into PostgreSQL. Built for AI agent experimentation.

## Capabilities (Now)

- Exposes task creation JSON Schema (GET /mcp/schema/tasks)
- Bulk insert tasks (POST /mcp/tasks) with status/priority validation
- Aggregate summary (GET /mcp/tasks/summary)
- Help/metadata (GET /mcp/help)
- Health check (GET /mcp/health)

## Fast Start (Docker Only)

```bash
git clone <repo-url>
cd mcp-ai-powered-data-injection
docker-compose up -d --build
# Wait for postgres healthy then app available at http://localhost:8000
```

Check health:

```bash
curl -s localhost:8000/mcp/health
```

## Endpoints Cheat Sheet

| Method | Path               | Purpose                     |
| ------ | ------------------ | --------------------------- |
| GET    | /mcp/health        | Service status              |
| GET    | /mcp/schema/tasks  | JSON Schema + allowed enums |
| POST   | /mcp/tasks         | Bulk create tasks (array)   |
| GET    | /mcp/tasks/summary | Aggregated counts & stats   |
| GET    | /mcp/help          | Self-describing metadata    |

### Example Insert

```bash
curl -X POST localhost:8000/mcp/tasks \
  -H 'Content-Type: application/json' \
  -d '[{"title":"Example","status":"pending","priority":"medium"}]'
```

### Example Summary

```bash
curl -s localhost:8000/mcp/tasks/summary | jq
```

## Local Dev (Optional, without Docker app container)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
docker-compose up -d postgres   # if only DB needed
uvicorn app.main:app --reload
```

Adjust DB via env (defaults align with compose app service):

```
TASK_DB_HOST=localhost
TASK_DB_PORT=5433
TASK_DB_NAME=task_manager
TASK_DB_USER=task_user
TASK_DB_PASSWORD=task_password
```

## Stopping

```bash
docker-compose down            # keep data
docker-compose down -v         # delete data volume
```

## Next Planned Enhancements

1. Automated realistic task generation (1000 items)
2. Logging & request IDs
3. Test suite (pytest) & benchmark script

## Tech Stack

FastAPI, SQLAlchemy 2.x, psycopg3, PostgreSQL 15, Docker Compose.

KISS Principles: few dependencies, explicit endpoints, minimal layers, env-driven config.
