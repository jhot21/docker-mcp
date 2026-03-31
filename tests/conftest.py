import os

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    """FastAPI test client with auth disabled."""
    os.environ.pop("MCP_API_KEY", None)
    from docker_mcp.app import create_app

    return TestClient(create_app())
