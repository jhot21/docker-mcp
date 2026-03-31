"""
Integration tests — require a live Docker daemon.
Run with: task test-integration

These tests spin up a real container, exercise the tools against it,
then remove it. They are skipped in CI unless explicitly enabled.
"""

import time

import docker
import pytest

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def docker_client():
    return docker.from_env()


@pytest.fixture(scope="module")
def test_container(docker_client):
    """Start a short-lived container that emits logs, then clean up."""
    container = docker_client.containers.run(
        "busybox",
        command='sh -c "echo hello-from-mcp; echo error-line >&2; sleep 30"',
        detach=True,
        name="docker-mcp-integration-test",
        remove=False,
    )
    time.sleep(1)  # Let it emit logs
    yield container
    container.remove(force=True)


def test_list_containers_finds_test_container(test_container):
    from docker_mcp.tools.read.containers import list_containers

    result = list_containers(all=False)
    names = [c["name"] for c in result]
    assert any("docker-mcp-integration-test" in name for name in names)


def test_list_containers_all_includes_stopped():
    from docker_mcp.tools.read.containers import list_containers

    running = list_containers(all=False)
    all_containers = list_containers(all=True)
    # all_containers should be >= running
    assert len(all_containers) >= len(running)


def test_get_container_returns_detail(test_container):
    from docker_mcp.tools.read.containers import get_container

    result = get_container(test_container.id)
    assert "docker-mcp-integration-test" in result["name"]
    assert result["image"] is not None
    assert "networks" in result
    assert "environment" in result


def test_get_container_by_name(test_container):
    from docker_mcp.tools.read.containers import get_container

    result = get_container("docker-mcp-integration-test")
    assert result["short_id"] == test_container.short_id


def test_get_container_not_found_raises():
    from fastmcp.exceptions import ToolError

    from docker_mcp.tools.read.containers import get_container

    with pytest.raises(ToolError, match="not found"):
        get_container("definitely-does-not-exist-xyzabc")


def test_get_logs_returns_output(test_container):
    from docker_mcp.tools.read.logs import get_logs

    result = get_logs(test_container.id, timestamps=False)
    assert "hello-from-mcp" in result


def test_get_logs_tail_limits_lines(test_container):
    from docker_mcp.tools.read.logs import get_logs

    result = get_logs(test_container.id, tail=1, timestamps=False)
    lines = [line for line in result.splitlines() if line.strip()]
    assert len(lines) <= 1


def test_get_logs_pattern_filters(test_container):
    from docker_mcp.tools.read.logs import get_logs

    result = get_logs(test_container.id, pattern="hello", timestamps=False)
    assert "hello-from-mcp" in result
    # stderr line should not appear (doesn't match 'hello')
    assert "error-line" not in result


def test_get_logs_timestamps_prefix(test_container):
    from docker_mcp.tools.read.logs import get_logs

    result = get_logs(test_container.id, tail=5, timestamps=True)
    # Timestamps look like 2024-01-01T...
    lines = [line for line in result.splitlines() if line.strip()]
    assert any("T" in line and "Z" in line for line in lines)
