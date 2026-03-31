import os
from unittest.mock import patch

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import Response
from starlette.routing import Route
from starlette.testclient import TestClient


async def _ok(request: Request) -> Response:
    return Response("ok", status_code=200)


def _make_client():
    from docker_mcp.auth import BearerAuthMiddleware

    app = BearerAuthMiddleware(Starlette(routes=[Route("/test", _ok)]))
    return TestClient(app, raise_server_exceptions=False)


def test_no_api_key_set_allows_all_requests():
    client = _make_client()
    with patch.dict(os.environ, {}, clear=True):
        os.environ.pop("MCP_API_KEY", None)
        response = client.get("/test")
    assert response.status_code == 200


def test_api_key_set_rejects_missing_auth_header():
    client = _make_client()
    with patch.dict(os.environ, {"MCP_API_KEY": "mysecret"}):
        response = client.get("/test")
    assert response.status_code == 401


def test_api_key_set_rejects_wrong_key():
    client = _make_client()
    with patch.dict(os.environ, {"MCP_API_KEY": "mysecret"}):
        response = client.get("/test", headers={"Authorization": "Bearer wrongkey"})
    assert response.status_code == 401


def test_api_key_set_rejects_malformed_header():
    client = _make_client()
    with patch.dict(os.environ, {"MCP_API_KEY": "mysecret"}):
        response = client.get("/test", headers={"Authorization": "mysecret"})
    assert response.status_code == 401


def test_api_key_set_accepts_correct_key():
    client = _make_client()
    with patch.dict(os.environ, {"MCP_API_KEY": "mysecret"}):
        response = client.get("/test", headers={"Authorization": "Bearer mysecret"})
    assert response.status_code == 200


def test_unauthorized_response_includes_www_authenticate_header():
    client = _make_client()
    with patch.dict(os.environ, {"MCP_API_KEY": "mysecret"}):
        response = client.get("/test")
    assert "WWW-Authenticate" in response.headers
    assert response.headers["WWW-Authenticate"] == "Bearer"
