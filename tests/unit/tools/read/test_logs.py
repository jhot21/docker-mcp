import time
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import docker.errors
import pytest
from fastmcp.exceptions import ToolError

from docker_mcp.tools.read.logs import get_logs


def _make_log_container(log_bytes: bytes = b"line1\nline2\nline3\n"):
    mock_client = MagicMock()
    mock_container = MagicMock()
    mock_client.containers.get.return_value = mock_container
    mock_container.logs.return_value = log_bytes
    return mock_client, mock_container


@patch("docker_mcp.tools.read.logs.get_client")
def test_get_logs_default_tail_100(mock_get_client):
    mock_client, mock_container = _make_log_container()
    mock_get_client.return_value = mock_client

    get_logs("my-container")

    mock_container.logs.assert_called_once_with(
        stdout=True,
        stderr=True,
        timestamps=True,
        tail=100,
        since=None,
        until=None,
    )


@patch("docker_mcp.tools.read.logs.get_client")
def test_get_logs_returns_lines_as_string(mock_get_client):
    mock_client, _ = _make_log_container(b"alpha\nbeta\ngamma\n")
    mock_get_client.return_value = mock_client

    result = get_logs("my-container", timestamps=False)

    assert result == "alpha\nbeta\ngamma"


@patch("docker_mcp.tools.read.logs.get_client")
def test_get_logs_tail_and_head_mutually_exclusive(mock_get_client):
    mock_client, _ = _make_log_container()
    mock_get_client.return_value = mock_client

    with pytest.raises(ToolError, match="mutually exclusive"):
        get_logs("my-container", tail=10, head=10)


@patch("docker_mcp.tools.read.logs.get_client")
def test_get_logs_head_returns_first_n_lines(mock_get_client):
    mock_client, _ = _make_log_container(b"a\nb\nc\nd\ne\n")
    mock_get_client.return_value = mock_client

    result = get_logs("my-container", tail=None, head=3, timestamps=False)

    assert result == "a\nb\nc"


@patch("docker_mcp.tools.read.logs.get_client")
def test_get_logs_pattern_filters_lines(mock_get_client):
    mock_client, _ = _make_log_container(b"ERROR: bad thing\nINFO: ok\nERROR: another\n")
    mock_get_client.return_value = mock_client

    result = get_logs("my-container", pattern="ERROR", timestamps=False)

    lines = result.splitlines()
    assert len(lines) == 2
    assert all("ERROR" in line for line in lines)


@patch("docker_mcp.tools.read.logs.get_client")
def test_get_logs_pattern_invalid_regex_falls_back_to_substring(mock_get_client):
    mock_client, _ = _make_log_container(b"foo[bar\nbaz\n")
    mock_get_client.return_value = mock_client

    # "[bar" is invalid regex (unclosed bracket) — should fall back to substring match
    result = get_logs("my-container", pattern="[bar", timestamps=False)
    assert "foo[bar" in result
    assert "baz" not in result


@patch("docker_mcp.tools.read.logs.get_client")
def test_get_logs_last_minutes_sets_since_timestamp(mock_get_client):
    mock_client, mock_container = _make_log_container(b"")
    mock_get_client.return_value = mock_client

    before = int(time.time()) - 300
    get_logs("my-container", last_minutes=5)
    after = int(time.time()) - 300 + 1  # +1s for test execution slack

    call_kwargs = mock_container.logs.call_args[1]
    assert before <= call_kwargs["since"] <= after


@patch("docker_mcp.tools.read.logs.get_client")
def test_get_logs_last_minutes_overrides_since(mock_get_client):
    mock_client, mock_container = _make_log_container(b"")
    mock_get_client.return_value = mock_client

    explicit_since = datetime(2020, 1, 1, tzinfo=timezone.utc)

    before = int(time.time()) - 60
    get_logs("my-container", since=explicit_since, last_minutes=1)

    call_kwargs = mock_container.logs.call_args[1]
    # last_minutes should have overridden the explicit since
    assert call_kwargs["since"] >= before


@patch("docker_mcp.tools.read.logs.get_client")
def test_get_logs_container_not_found(mock_get_client):
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client
    mock_client.containers.get.side_effect = docker.errors.NotFound("not found")

    with pytest.raises(ToolError, match="not found"):
        get_logs("missing")
