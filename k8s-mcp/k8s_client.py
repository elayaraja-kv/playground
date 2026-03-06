from kubernetes import client, config
from kubernetes.client.rest import ApiException


def load_config():
    config.load_kube_config()


def _api_client(context: str | None) -> client.ApiClient:
    if context:
        return config.new_client_from_config(context=context)
    return client.ApiClient()


def list_contexts() -> list[dict]:
    contexts, active = config.list_kube_config_contexts()
    return [
        {"name": ctx["name"], "cluster": ctx["context"].get("cluster"), "active": ctx["name"] == active["name"]}
        for ctx in contexts
    ]


def list_namespaces(context: str | None = None) -> list[dict]:
    v1 = client.CoreV1Api(api_client=_api_client(context))
    result = v1.list_namespace()
    return [
        {"name": ns.metadata.name, "status": ns.status.phase}
        for ns in result.items
    ]


def list_pods(namespace: str = "default", context: str | None = None) -> list[dict]:
    v1 = client.CoreV1Api(api_client=_api_client(context))
    result = v1.list_namespaced_pod(namespace)
    return [
        {
            "name": pod.metadata.name,
            "namespace": pod.metadata.namespace,
            "status": pod.status.phase,
            "ready": all(
                cs.ready for cs in (pod.status.container_statuses or [])
            ),
            "node": pod.spec.node_name,
        }
        for pod in result.items
    ]


def list_deployments(namespace: str = "default", context: str | None = None) -> list[dict]:
    apps = client.AppsV1Api(api_client=_api_client(context))
    result = apps.list_namespaced_deployment(namespace)
    return [
        {
            "name": d.metadata.name,
            "namespace": d.metadata.namespace,
            "replicas": d.spec.replicas,
            "ready": d.status.ready_replicas or 0,
            "available": d.status.available_replicas or 0,
        }
        for d in result.items
    ]


def get_pod_logs(name: str, namespace: str = "default", tail_lines: int = 100, context: str | None = None) -> str:
    v1 = client.CoreV1Api(api_client=_api_client(context))
    try:
        return v1.read_namespaced_pod_log(
            name=name,
            namespace=namespace,
            tail_lines=tail_lines,
        )
    except ApiException as e:
        return f"Error fetching logs: {e.reason}"


def scale_deployment(name: str, namespace: str, replicas: int, context: str | None = None) -> str:
    apps = client.AppsV1Api(api_client=_api_client(context))
    try:
        apps.patch_namespaced_deployment_scale(
            name=name,
            namespace=namespace,
            body={"spec": {"replicas": replicas}},
        )
        return f"Scaled {namespace}/{name} to {replicas} replicas"
    except ApiException as e:
        return f"Error scaling: {e.reason}"


def get_events(namespace: str = "default", context: str | None = None) -> list[dict]:
    v1 = client.CoreV1Api(api_client=_api_client(context))
    result = v1.list_namespaced_event(namespace)
    events = sorted(result.items, key=lambda e: e.last_timestamp or e.event_time or "", reverse=True)
    return [
        {
            "name": e.involved_object.name,
            "kind": e.involved_object.kind,
            "reason": e.reason,
            "message": e.message,
            "type": e.type,
            "count": e.count,
        }
        for e in events[:20]
    ]


def apply_manifest(manifest: dict, context: str | None = None) -> str:
    from kubernetes.utils import create_from_dict
    api_client = _api_client(context)
    try:
        create_from_dict(api_client, manifest)
        kind = manifest.get("kind", "resource")
        name = manifest.get("metadata", {}).get("name", "unknown")
        return f"Created {kind}/{name}"
    except Exception as e:
        return f"Error applying manifest: {e}"


def delete_resource(kind: str, name: str, namespace: str = "default", context: str | None = None) -> str:
    api_client = _api_client(context)
    try:
        kind_lower = kind.lower()
        if kind_lower == "pod":
            client.CoreV1Api(api_client=api_client).delete_namespaced_pod(name, namespace)
        elif kind_lower == "deployment":
            client.AppsV1Api(api_client=api_client).delete_namespaced_deployment(name, namespace)
        elif kind_lower == "service":
            client.CoreV1Api(api_client=api_client).delete_namespaced_service(name, namespace)
        else:
            return f"Unsupported kind: {kind}"
        return f"Deleted {kind}/{name} from {namespace}"
    except ApiException as e:
        return f"Error deleting: {e.reason}"
