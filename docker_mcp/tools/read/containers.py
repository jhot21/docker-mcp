import docker.errors
from fastmcp.exceptions import ToolError

from docker_mcp.docker_client import get_client


def list_containers(all: bool = False) -> list[dict]:
    """List Docker containers. Set all=True to include stopped containers."""
    client = get_client()
    try:
        containers = client.containers.list(all=all)
    except docker.errors.APIError as e:
        raise ToolError(f"Docker API error: {e.explanation}") from e
    return [_summarize(c) for c in containers]


def _summarize(container) -> dict:
    return {
        "id": container.short_id,
        "name": container.name,
        "image": container.image.tags[0] if container.image.tags else container.image.short_id,
        "status": container.status,
        "state": container.attrs.get("State", {}).get("Status", "unknown"),
        "ports": container.ports,
        "created": container.attrs.get("Created", ""),
    }


def get_container(container_id: str) -> dict:
    """Get detailed information about a container by ID or name."""
    client = get_client()
    try:
        c = client.containers.get(container_id)
    except docker.errors.NotFound:
        raise ToolError(f"Container '{container_id}' not found")
    except docker.errors.APIError as e:
        raise ToolError(f"Docker API error: {e.explanation}") from e

    attrs = c.attrs
    return {
        "id": c.id,
        "short_id": c.short_id,
        "name": c.name,
        "image": c.image.tags[0] if c.image.tags else c.image.short_id,
        "status": c.status,
        "state": attrs["State"]["Status"],
        "ports": c.ports,
        "networks": {
            name: {"ip": net["IPAddress"], "gateway": net["Gateway"]}
            for name, net in attrs["NetworkSettings"]["Networks"].items()
        },
        "environment": attrs["Config"]["Env"] or [],
        "mounts": [
            {"source": m["Source"], "destination": m["Destination"], "mode": m["Mode"]}
            for m in attrs["Mounts"]
        ],
        "labels": attrs["Config"]["Labels"] or {},
        "resource_limits": {
            "memory_bytes": attrs["HostConfig"]["Memory"],
            "cpu_shares": attrs["HostConfig"]["CpuShares"],
        },
        "created": attrs["Created"],
        "started": attrs["State"]["StartedAt"],
    }
