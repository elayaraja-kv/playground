# k8s-mcp — Claude Instructions

## Project Overview

Python MCP server exposing Kubernetes tools to Claude. Uses `FastMCP` from `mcp[cli]` and the official `kubernetes` Python client.

## Key Files

- `server.py` — MCP tool definitions (FastMCP decorators)
- `k8s_client.py` — Kubernetes API wrapper functions
- `pyproject.toml` — Project metadata and dependencies

## Environment

- Python: `/Library/Frameworks/Python.framework/Versions/3.13/bin/python3`
- Dependencies installed via `pip install` (NOT editable install)
- MCP config: `$HOME/.claude/mcp.json` (global user-level)
- Cluster: `nz3es-kind-cluster` (kind), context: `kind-nz3es-kind-cluster`

## Running

```bash
python3 server.py
```

The server uses stdio transport (default for FastMCP). Do not add `--transport` flags unless needed.

## Adding Tools

1. Add a function in `k8s_client.py` using the `kubernetes` client
2. Add a corresponding `@mcp.tool()` in `server.py` that calls it and returns JSON

Keep `k8s_client.py` as a pure wrapper (no MCP imports) and `server.py` as the MCP layer only.

## Dependencies

```text
mcp[cli]>=1.0.0
kubernetes>=31.0.0
```

Install with:

```bash
pip install mcp[cli] kubernetes
```

## Multi-cluster / Context Support

All tools accept an optional `context` parameter (kubeconfig context name). Use `list_contexts` to discover available contexts. If `context` is omitted or empty, the current default context is used.

`_api_client(context)` in `k8s_client.py` creates a per-call client using `config.new_client_from_config(context=...)` when a context is provided, or falls back to the default `ApiClient()`.

## Supported Resource Kinds for `delete_resource`

Currently: `Pod`, `Deployment`, `Service`. Add new kinds in `k8s_client.delete_resource`.
