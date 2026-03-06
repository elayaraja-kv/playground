# k8s-mcp

A Python MCP (Model Context Protocol) server that exposes Kubernetes cluster management tools to Claude.

## Overview

This server wraps the Kubernetes Python client and exposes common cluster operations as MCP tools, enabling Claude to inspect and manage a Kubernetes cluster directly.

## Requirements

- Python 3.11+
- A valid `kubeconfig` file (e.g., `~/.kube/config`)
- Access to a Kubernetes cluster

## Installation

```bash
pip install mcp[cli] kubernetes
```

Or install from the project:

```bash
pip install .
```

## Usage

Run the server directly:

```bash
python server.py
```

Or via the installed script:

```bash
k8s-mcp
```

### MCP Configuration

Add to `~/.claude/mcp.json`:

```json
{
  "mcpServers": {
    "k8s-mcp": {
      "command": "/Library/Frameworks/Python.framework/Versions/3.13/bin/python3",
      "args": ["$HOME/git/playground/k8s-mcp/server.py"]
    }
  }
}
```

## Available Tools

| Tool | Description |
| --- | --- |
| `list_contexts` | List all kubeconfig contexts and which is active |
| `list_namespaces` | List all namespaces in the cluster |
| `list_pods` | List all pods in a namespace |
| `list_deployments` | List all deployments in a namespace |
| `get_pod_logs` | Get logs from a pod (tail N lines) |
| `scale_deployment` | Scale a deployment to N replicas |
| `get_events` | Get recent events from a namespace |
| `apply_manifest` | Create a resource from a JSON manifest |
| `delete_resource` | Delete a Pod, Deployment, or Service |

All tools accept an optional `context` parameter (kubeconfig context name). If omitted, the current default context is used.

## Project Structure

```text
k8s-mcp/
├── server.py        # FastMCP tool definitions
├── k8s_client.py    # Kubernetes client wrapper
└── pyproject.toml   # Project metadata and dependencies
```

## Cluster

Targets the local kind cluster `nz3es-kind-cluster` via kubeconfig context `kind-nz3es-kind-cluster`.
