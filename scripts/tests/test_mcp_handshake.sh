#!/usr/bin/env bash
# Exercise the installed distribution, independent of the working directory.
set -euo pipefail
TRANSPORT_TYPE=stdio LOG_LEVEL=ERROR "${PYTHON:-python3}" -I - <<'PY'
import json
import subprocess
import sys
from importlib.metadata import version

messages = [
    {"id": 1, "method": "initialize", "params": {
        "protocolVersion": "2025-11-25", "capabilities": {},
        "clientInfo": {"name": "release-check", "version": "1"},
    }},
    {"method": "notifications/initialized"},
    {"id": 2, "method": "tools/list", "params": {}},
]
payload = "".join(json.dumps({"jsonrpc": "2.0", **m}) + "\n" for m in messages)
run = subprocess.run(
    [sys.executable, "-I", "-m", "mingli_mcp"], input=payload,
    text=True, stdout=subprocess.PIPE, timeout=30, check=True,
)
responses = [json.loads(line) for line in run.stdout.splitlines()]
if len(responses) != 2 or any("error" in r or r.get("jsonrpc") != "2.0" for r in responses):
    sys.exit("Expected two successful JSON-RPC replies")
replies = {r["id"]: r["result"] for r in responses}
installed = version("mingli-mcp")
if replies[1]["serverInfo"]["version"] != installed:
    sys.exit("Server version differs from installed distribution")
expected = {
    "get_ziwei_chart", "get_ziwei_fortune", "analyze_ziwei_palace",
    "get_bazi_chart", "get_bazi_fortune", "analyze_bazi_element", "list_fortune_systems",
}
names = [tool["name"] for tool in replies[2]["tools"]]
if not expected.issubset(names) or len(names) != len(set(names)):
    sys.exit(f"Missing or duplicated MCP tools: {names}")
print(f"Installed mingli-mcp {installed}: initialized, {len(names)} distinct tools")
PY
