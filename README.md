# playground

Personal playground for experimenting with various technologies (Valkey, Kafka, Postgres, etc.)

## Projects

| Directory | Description |
| --- | --- |
| [k8s-mcp/](k8s-mcp/) | Custom Python MCP server for Kubernetes (learning project) |
| [valkey/](valkey/) | Valkey experimentation |

## MCP Servers for Kubernetes

Two MCP servers are configured for interacting with Kubernetes clusters via Claude.

### Configuration

MCP servers can be configured at two levels:

| Scope | Location | Applies to |
| --- | --- | --- |
| Global | `~/.claude/mcp.json` | All projects |
| Project | `.mcp.json` (workspace root) | This project only |

> **Note:** There is a [known bug](https://github.com/anthropics/claude-code/issues/24770) in the Claude Code VS Code extension where global `~/.claude/mcp.json` servers are not loaded. Use the project-level `.mcp.json` as a workaround until fixed.

The project-level `.mcp.json` is committed at the root of this repo and includes both servers.

### Verifying which MCP server answered

Each tool is prefixed with its server name: `mcp__<server-name>__<tool>`. For example:

- `mcp__kubernetes__namespaces_list` → Red Hat `kubernetes-mcp-server`
- `mcp__k8s-mcp__list_namespaces` → custom Python server

You can also inspect activity in VS Code via **Output** panel (`Cmd+Shift+U`) and selecting the server name from the dropdown.

---

### 1. `kubernetes` — Red Hat `kubernetes-mcp-server` (recommended)

Installed via Homebrew. Native Go binary, no external dependencies. Talks directly to the Kubernetes API — not a kubectl wrapper. Supports any resource type including CRDs, multi-cluster, and configurable safety modes.

```json
{
  "mcpServers": {
    "kubernetes": {
      "command": "kubernetes-mcp-server"
    }
  }
}
```

**Install:**

```bash
brew install kubernetes-mcp-server
```

**Key flags:**

```bash
# Read-only mode (disables destructive operations)
kubernetes-mcp-server --disable-destructive

# Disable multi-cluster tools (single context only)
kubernetes-mcp-server --disable-multi-cluster

# Explicit kubeconfig
kubernetes-mcp-server --kubeconfig $HOME/.kube/config

# SSE mode (remote/shared use)
kubernetes-mcp-server --port 8080
```

**Multi-cluster:** Natively supported — Claude can switch contexts per operation without any extra config.

**Source:** [github.com/containers/kubernetes-mcp-server](https://github.com/containers/kubernetes-mcp-server)

---

### 2. `k8s-mcp` — Custom Python MCP server

Located at [k8s-mcp/](k8s-mcp/). Built as a learning project. Lightweight, easy to extend with custom tools. See [k8s-mcp/README.md](k8s-mcp/README.md) for details.

---

## Cluster

Local kind cluster: `nz3es-kind-cluster`, context: `kind-nz3es-kind-cluster`
