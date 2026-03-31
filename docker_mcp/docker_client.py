import docker

_client: docker.DockerClient | None = None


def get_client() -> docker.DockerClient:
    """Return a shared Docker client.

    Connects on first call via DOCKER_HOST or /var/run/docker.sock.
    """
    global _client
    if _client is None:
        _client = docker.from_env()
    return _client
