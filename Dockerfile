# Build minimal image for FastAPI app
FROM python:3.13-slim

WORKDIR /app

# Install system deps (use slim instead of alpine to ensure broader wheel availability for Python 3.13)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Optional: uncomment if you later need build tooling (e.g., for packages without wheels)
# RUN apt-get update && apt-get install -y --no-install-recommends build-essential && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY mcp_server_http.py ./

# Expose FastAPI port
EXPOSE 8000

ENV TASK_DB_HOST=postgres \
    TASK_DB_PORT=5432 \
    TASK_DB_NAME=task_manager \
    TASK_DB_USER=task_user \
    TASK_DB_PASSWORD=task_password

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
