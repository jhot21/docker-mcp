import pytest
from unittest.mock import MagicMock, patch

import docker.errors
from fastmcp.exceptions import ToolError


def _make_container(
    id="abc123def456789",
    short_id="abc123d",
    name="/my-container",
    image_tags=["nginx:latest"],
    status="running",
    ports={"80/tcp": [{"HostIp": "0.0.0.0", "HostPort": "8080"}]},
):
    c = MagicMock()
    c.id = id
    c.short_id = short_id
    c.name = name
    c.image.tags = image_tags
    c.image.short_id = id[:12]
    c.status = status
    c.ports = ports
    c.attrs = {
        "State": {"Status": status, "StartedAt": "2024-01-01T00:01:00Z"},
        "Created": "2024-01-01T00:00:00Z",
        "Config": {
            "Env": ["PATH=/usr/bin", "FOO=bar"],
            "Labels": {"maintainer": "test"},
        },
        "NetworkSettings": {
            "Networks": {
                "bridge": {"IPAddress": "172.17.0.2", "Gateway": "172.17.0.1"}
            }
        },
        "Mounts": [
            {"Source": "/host/data", "Destination": "/data", "Mode": "rw"}
        ],
        "HostConfig": {"Memory": 0, "CpuShares": 0},
    }
    return c


@patch("docker_mcp.tools.read.containers.get_client")
def test_list_containers_calls_list_running_only(mock_get_client):
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client
    mock_client.containers.list.return_value = []

    from docker_mcp.tools.read.containers import list_containers
    list_containers()

    mock_client.containers.list.assert_called_once_with(all=False)


@patch("docker_mcp.tools.read.containers.get_client")
def test_list_containers_all_true(mock_get_client):
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client
    mock_client.containers.list.return_value = []

    from docker_mcp.tools.read.containers import list_containers
    list_containers(all=True)

    mock_client.containers.list.assert_called_once_with(all=True)


@patch("docker_mcp.tools.read.containers.get_client")
def test_list_containers_returns_summary_fields(mock_get_client):
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client
    mock_client.containers.list.return_value = [_make_container()]

    from docker_mcp.tools.read.containers import list_containers
    result = list_containers()

    assert len(result) == 1
    assert set(result[0].keys()) == {"id", "name", "image", "status", "state", "ports", "created"}
    assert result[0]["name"] == "/my-container"
    assert result[0]["image"] == "nginx:latest"
    assert result[0]["status"] == "running"


@patch("docker_mcp.tools.read.containers.get_client")
def test_list_containers_image_fallback_to_short_id(mock_get_client):
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client
    container = _make_container(image_tags=[])
    mock_client.containers.list.return_value = [container]

    from docker_mcp.tools.read.containers import list_containers
    result = list_containers()

    assert result[0]["image"] == container.image.short_id


@patch("docker_mcp.tools.read.containers.get_client")
def test_get_container_returns_full_detail(mock_get_client):
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client
    mock_client.containers.get.return_value = _make_container()

    from docker_mcp.tools.read.containers import get_container
    result = get_container("my-container")

    mock_client.containers.get.assert_called_once_with("my-container")
    assert result["name"] == "/my-container"
    assert result["networks"] == {"bridge": {"ip": "172.17.0.2", "gateway": "172.17.0.1"}}
    assert result["environment"] == ["PATH=/usr/bin", "FOO=bar"]
    assert result["mounts"] == [{"source": "/host/data", "destination": "/data", "mode": "rw"}]
    assert result["labels"] == {"maintainer": "test"}
    assert result["resource_limits"] == {"memory_bytes": 0, "cpu_shares": 0}


@patch("docker_mcp.tools.read.containers.get_client")
def test_get_container_not_found_raises_tool_error(mock_get_client):
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client
    mock_client.containers.get.side_effect = docker.errors.NotFound("not found")

    from docker_mcp.tools.read.containers import get_container
    with pytest.raises(ToolError, match="not found"):
        get_container("missing-container")
