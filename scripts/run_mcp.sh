#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

# ==============================================
# MCP Server Launcher (idempotent, silent stdout)
# ----------------------------------------------
# Env knobs:
#   PYTHON_BIN       : override python interpreter (default python3.13 or python3)
#   FORCE_RECREATE   : if set to 1, always recreate the virtualenv
#   NO_INSTALL       : if set to 1, skip dependency installation (assumes already present)
#   MCP_API_BASE     : base URL for FastAPI app (default http://localhost:8000)
#   MCP_HTTP_TIMEOUT : HTTP timeout seconds (default 30)
# ==============================================

# Detect preferred Python
DEFAULT_PY=python3.13
if ! command -v python3.13 >/dev/null 2>&1; then
  DEFAULT_PY=python3
fi
PYTHON_BIN=${PYTHON_BIN:-$DEFAULT_PY}

VENV=.venv
INTERP_PATH=$(command -v "$PYTHON_BIN" || true)

needs_recreate=false
if [[ ! -f $VENV/pyvenv.cfg ]]; then
  needs_recreate=true
elif ! grep -q "$INTERP_PATH" "$VENV/pyvenv.cfg" 2>/dev/null; then
  needs_recreate=true
elif [[ ${FORCE_RECREATE:-0} == 1 ]]; then
  needs_recreate=true
fi

if [[ "$needs_recreate" == true ]]; then
  echo "[launcher] (re)creating virtualenv with $PYTHON_BIN" 1>&2
  # Clean aggressively; ignore errors if partial deletion occurs
  rm -rf "$VENV" || true
  "$PYTHON_BIN" -m venv "$VENV"
  # Upgrade core tooling for reproducibility
  if [[ ${NO_INSTALL:-0} != 1 ]]; then
    echo "[launcher] Installing requirements (this may take a moment)..." 1>&2
    "$VENV/bin/pip" install --upgrade pip setuptools wheel >/dev/null 2>&2 || true
    if ! "$VENV/bin/pip" install -r requirements.txt >/dev/null 2>&1; then
      echo "[launcher] Failed to install requirements (see manual run for details)" 1>&2
      exit 1
    fi
  fi
else
  # Ensure deps present (best-effort) if mcp not importable
  if [[ ${NO_INSTALL:-0} != 1 ]] && ! "$VENV/bin/python" -c "import mcp, httpx" 2>/dev/null; then
    echo "[launcher] Dependencies missing; installing requirements..." 1>&2
    if ! "$VENV/bin/pip" install -r requirements.txt >/dev/null 2>&1; then
      echo "[launcher] Failed to install missing requirements" 1>&2
      exit 1
    fi
  fi
fi

source "$VENV/bin/activate"

export MCP_API_BASE=${MCP_API_BASE:-http://localhost:8000}
export MCP_HTTP_TIMEOUT=${MCP_HTTP_TIMEOUT:-30}

echo "[launcher] Using $(python --version) at $(which python)" 1>&2
echo "[launcher] MCP_API_BASE=$MCP_API_BASE" 1>&2

# Exec server (no output on stdout except protocol JSON)
exec python mcp_server_http.py