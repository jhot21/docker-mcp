from unittest.mock import MagicMock, patch


@patch("docker_mcp.docker_client.docker")
def test_get_client_returns_docker_client(mock_docker):
    mock_docker.from_env.return_value = MagicMock()
    # Reset module-level singleton before test
    import docker_mcp.docker_client as dc

    dc._client = None

    from docker_mcp.docker_client import get_client

    result = get_client()

    mock_docker.from_env.assert_called_once()
    assert result is mock_docker.from_env.return_value


@patch("docker_mcp.docker_client.docker")
def test_get_client_returns_same_instance(mock_docker):
    mock_docker.from_env.return_value = MagicMock()
    import docker_mcp.docker_client as dc

    dc._client = None

    from docker_mcp.docker_client import get_client

    first = get_client()
    second = get_client()

    assert first is second
    mock_docker.from_env.assert_called_once()  # not twice
