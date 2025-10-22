# MCP AI-Powered Data Injection

Minimal FastAPI service exposing MCP-style REST endpoints for inserting and summarizing task data into PostgreSQL. Built for AI agent experimentation.

## Capabilities (Now)

- Health check (GET /mcp/health)
- Task schema exposure (GET /mcp/schema/tasks)
- Bulk insert tasks (POST /mcp/tasks)
- Deterministic synthetic generation (POST /mcp/tasks/generate)
- Aggregate summary (GET /mcp/tasks/summary)
- Help / endpoint metadata (GET /mcp/help)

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

| Method | Path                | Purpose                       |
| ------ | ------------------- | ----------------------------- |
| GET    | /mcp/health         | Service status                |
| GET    | /mcp/schema/tasks   | JSON Schema + allowed enums   |
| POST   | /mcp/tasks          | Bulk create tasks (array)     |
| POST   | /mcp/tasks/generate | Deterministic synthetic tasks |
| GET    | /mcp/tasks/summary  | Aggregated counts & stats     |
| GET    | /mcp/help           | Self-describing metadata      |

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

1. Random / seeded generation mode (optional randomness)
2. AI agent integration workflow & prompt examples
3. Logging & request IDs
4. Test suite (pytest) & lightweight performance check
5. Documentation of 1000-record insertion run

## Tech Stack

FastAPI, SQLAlchemy 2.x, psycopg3, PostgreSQL 15, Docker Compose.

KISS Principles: few dependencies, explicit endpoints, minimal layers, env-driven config.
