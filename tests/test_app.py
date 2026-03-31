import os
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client():
    os.environ.pop("MCP_API_KEY", None)
    from docker_mcp.app import create_app

    return TestClient(create_app())


def test_health_returns_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_api_tools_returns_list(client):
    response = client.get("/api/tools")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_api_tools_includes_all_tools(client):
    response = client.get("/api/tools")
    names = {t["name"] for t in response.json()}
    assert names == {"list_containers", "get_container", "get_logs"}


def test_api_tools_includes_parameter_schemas(client):
    response = client.get("/api/tools")
    tools = {t["name"]: t for t in response.json()}
    logs = tools["get_logs"]
    assert "container_id" in logs["parameters"]
    assert "tail" in logs["parameters"]
    assert logs["parameters"]["timestamps"]["default"] is True


def test_landing_page_returns_html(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "docker-mcp" in response.text


def test_mcp_no_auth_does_not_return_401(client):
    # Without MCP_API_KEY, the MCP endpoint should not require auth
    # GET on a Streamable HTTP MCP endpoint may return 405, but not 401
    response = client.get("/mcp/")
    assert response.status_code != 401


def test_mcp_with_auth_rejects_unauthenticated(client):
    with patch.dict(os.environ, {"MCP_API_KEY": "testsecret"}):
        response = client.get("/mcp/")
    assert response.status_code == 401


def test_mcp_with_auth_accepts_correct_key(client):
    with patch.dict(os.environ, {"MCP_API_KEY": "testsecret"}):
        response = client.get("/mcp/", headers={"Authorization": "Bearer testsecret"})
    assert response.status_code != 401


def test_health_is_public_even_with_auth(client):
    with patch.dict(os.environ, {"MCP_API_KEY": "testsecret"}):
        response = client.get("/health")
    assert response.status_code == 200


def test_api_tools_is_public_even_with_auth(client):
    with patch.dict(os.environ, {"MCP_API_KEY": "testsecret"}):
        response = client.get("/api/tools")
    assert response.status_code == 200
