import json
from mcp.server.fastmcp import FastMCP
import k8s_client

k8s_client.load_config()

mcp = FastMCP("k8s-mcp")


@mcp.tool()
def list_contexts() -> str:
    """List all available kubeconfig contexts and which is active."""
    result = k8s_client.list_contexts()
    return json.dumps(result, indent=2)


@mcp.tool()
def list_namespaces(context: str = "") -> str:
    """List all namespaces in the cluster.

    Args:
        context: kubeconfig context name (default: current context)
    """
    result = k8s_client.list_namespaces(context or None)
    return json.dumps(result, indent=2)


@mcp.tool()
def list_pods(namespace: str = "default", context: str = "") -> str:
    """List all pods in a namespace.

    Args:
        namespace: Kubernetes namespace (default: "default")
        context: kubeconfig context name (default: current context)
    """
    result = k8s_client.list_pods(namespace, context or None)
    return json.dumps(result, indent=2)


@mcp.tool()
def list_deployments(namespace: str = "default", context: str = "") -> str:
    """List all deployments in a namespace.

    Args:
        namespace: Kubernetes namespace (default: "default")
        context: kubeconfig context name (default: current context)
    """
    result = k8s_client.list_deployments(namespace, context or None)
    return json.dumps(result, indent=2)


@mcp.tool()
def get_pod_logs(name: str, namespace: str = "default", tail_lines: int = 100, context: str = "") -> str:
    """Get logs from a pod.

    Args:
        name: Pod name
        namespace: Kubernetes namespace (default: "default")
        tail_lines: Number of log lines to return (default: 100)
        context: kubeconfig context name (default: current context)
    """
    return k8s_client.get_pod_logs(name, namespace, tail_lines, context or None)


@mcp.tool()
def scale_deployment(name: str, namespace: str, replicas: int, context: str = "") -> str:
    """Scale a deployment to a given number of replicas.

    Args:
        name: Deployment name
        namespace: Kubernetes namespace
        replicas: Desired number of replicas
        context: kubeconfig context name (default: current context)
    """
    return k8s_client.scale_deployment(name, namespace, replicas, context or None)


@mcp.tool()
def get_events(namespace: str = "default", context: str = "") -> str:
    """Get recent events from a namespace (useful for debugging).

    Args:
        namespace: Kubernetes namespace (default: "default")
        context: kubeconfig context name (default: current context)
    """
    result = k8s_client.get_events(namespace, context or None)
    return json.dumps(result, indent=2)


@mcp.tool()
def apply_manifest(manifest_json: str, context: str = "") -> str:
    """Apply a Kubernetes manifest (create resource).

    Args:
        manifest_json: Kubernetes manifest as a JSON string
        context: kubeconfig context name (default: current context)
    """
    try:
        manifest = json.loads(manifest_json)
    except json.JSONDecodeError as e:
        return f"Invalid JSON: {e}"
    return k8s_client.apply_manifest(manifest, context or None)


@mcp.tool()
def delete_resource(kind: str, name: str, namespace: str = "default", context: str = "") -> str:
    """Delete a Kubernetes resource.

    Args:
        kind: Resource kind (Pod, Deployment, Service)
        name: Resource name
        namespace: Kubernetes namespace (default: "default")
        context: kubeconfig context name (default: current context)
    """
    return k8s_client.delete_resource(kind, name, namespace, context or None)


def main():
    mcp.run()


if __name__ == "__main__":
    main()
