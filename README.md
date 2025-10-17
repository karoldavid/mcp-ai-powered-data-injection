# mcp-ai-powered-data-injection

Minimal Model Context Protocol (MCP) Server for AI-Powered Data Injection

## Getting Started

### Prerequisites

- Docker and Docker Compose
- Python 3.10 or higher
- pip (Python package manager)

### Quick Start

1. **Clone the repository**

   ```bash
   git clone <repository-url>
   cd mcp-ai-powered-data-injection
   ```

2. **Start the PostgreSQL database**

   ```bash
   docker-compose up -d
   ```

   This will start a PostgreSQL database with the task manager schema initialized.

3. **Set up Python virtual environment**

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate  # On macOS/Linux
   # or
   # .venv\Scripts\activate     # On Windows
   ```

4. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

5. **Verify database is running**
   ```bash
   docker-compose ps
   ```
   You should see the `task_manager_db` container running and healthy.

### Database Connection

The PostgreSQL database will be available at:

- **Host**: localhost
- **Port**: 5432
- **Database**: task_manager
- **Username**: task_user
- **Password**: task_password

### Stopping the Application

To stop the database:

```bash
docker-compose down
```

To stop and remove all data:

```bash
docker-compose down -v
```
