#!/usr/bin/env python3
"""Simple MCP stdio client for manual testing of mcp_server_http.py.

Usage examples:
  # List tools
  python scripts/mcp_client.py list

  # Call get_health
  python scripts/mcp_client.py call get_health

  # Insert tasks (JSON array after --data)
  python scripts/mcp_client.py call insert_tasks --data '[{"title":"Demo","description":"via client","status":"pending"}]'

  # Raw JSON-RPC line (after initialize already sent automatically)
  python scripts/mcp_client.py raw '{"jsonrpc":"2.0","id":99,"method":"tools/list"}'

Automatically sends initialize first, increments request ids, and pretty prints responses.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import threading
import queue
import time
from typing import Any, Dict

PYTHON = sys.executable or "python"
SERVER_SCRIPT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "mcp_server_http.py")
)


class MCPClient:
    def __init__(self, server: str):
        self.proc = subprocess.Popen(
            [PYTHON, server],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )
        self.out_q: queue.Queue[str] = queue.Queue()
        self.err_q: queue.Queue[str] = queue.Queue()
        threading.Thread(
            target=self._reader, args=(self.proc.stdout, self.out_q), daemon=True
        ).start()
        threading.Thread(
            target=self._reader, args=(self.proc.stderr, self.err_q), daemon=True
        ).start()
        self._next_id = 0
        self.initialized = False

    def _reader(self, stream, q):
        for line in stream:
            q.put(line.rstrip("\n"))

    def send(self, obj: Dict[str, Any]):
        if not self.proc.stdin:
            raise RuntimeError("stdin closed")
        line = json.dumps(obj, separators=(",", ":"))
        self.proc.stdin.write(line + "\n")
        self.proc.stdin.flush()

    def initialize(self):
        if self.initialized:
            return
        msg = {
            "jsonrpc": "2.0",
            "id": self._next_id,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "mcp_client", "version": "0.1"},
            },
        }
        self.send(msg)
        self._next_id += 1
        self.initialized = True
        self._wait_for_id(msg["id"])

    def _wait_for_id(self, id_value: int, timeout: float = 5.0):
        deadline = time.time() + timeout
        while time.time() < deadline:
            while not self.out_q.empty():
                line = self.out_q.get()
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError:
                    print(f"(stdout) {line}")
                    continue
                if obj.get("id") == id_value:
                    print(json.dumps(obj, indent=2))
                    return obj
                else:
                    print(json.dumps(obj, indent=2))
            time.sleep(0.05)
        raise TimeoutError(f"No response for id {id_value}")

    def list_tools(self):
        msg = {"jsonrpc": "2.0", "id": self._next_id, "method": "tools/list"}
        self.send(msg)
        self._wait_for_id(msg["id"])
        self._next_id += 1

    def call_tool(self, name: str, arguments: Dict[str, Any]):
        msg = {
            "jsonrpc": "2.0",
            "id": self._next_id,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        }
        self.send(msg)
        self._wait_for_id(msg["id"])
        self._next_id += 1

    def raw(self, raw_line: str):
        try:
            obj = json.loads(raw_line)
        except json.JSONDecodeError as e:
            raise SystemExit(f"Invalid JSON: {e}")
        if "id" not in obj:
            obj["id"] = self._next_id
        self.send(obj)
        self._wait_for_id(obj["id"])
        self._next_id = obj["id"] + 1

    def close(self):
        if self.proc.stdin:
            try:
                self.proc.stdin.close()
            except Exception:
                pass
        try:
            self.proc.terminate()
        except Exception:
            pass


def main():
    parser = argparse.ArgumentParser(description="MCP test client")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="List available tools")

    call_p = sub.add_parser("call", help="Call a tool by name")
    call_p.add_argument("name")
    call_p.add_argument(
        "--data", help="JSON object for arguments or array for tasks", default=None
    )

    raw_p = sub.add_parser(
        "raw", help="Send an arbitrary JSON-RPC line (after initialize)"
    )
    raw_p.add_argument("json_line")

    args = parser.parse_args()

    client = MCPClient(SERVER_SCRIPT)
    try:
        client.initialize()
        if args.command == "list":
            client.list_tools()
        elif args.command == "call":
            data: Any
            if args.data:
                try:
                    data = json.loads(args.data)
                except json.JSONDecodeError as e:
                    raise SystemExit(f"--data must be valid JSON: {e}")
            else:
                data = {}
            # Special convenience: if calling insert_tasks and data is a list, wrap it.
            if args.name == "insert_tasks" and isinstance(data, list):
                arguments = {"tasks": data}
            elif isinstance(data, dict):
                arguments = data
            else:
                raise SystemExit(
                    "For insert_tasks supply a JSON array or object; for other tools supply a JSON object"
                )
            client.call_tool(args.name, arguments)
        elif args.command == "raw":
            client.raw(args.json_line)
    finally:
        client.close()


if __name__ == "__main__":
    main()
