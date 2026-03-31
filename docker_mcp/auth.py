import os

from starlette.responses import Response
from starlette.types import ASGIApp, Receive, Scope, Send


class BearerAuthMiddleware:
    """
    ASGI middleware enforcing Bearer token auth when MCP_API_KEY env var is set.
    When MCP_API_KEY is unset or empty, all requests are allowed through.
    Auth is checked per-request so the key can be changed without restarting.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        api_key = os.getenv("MCP_API_KEY")
        if api_key and scope["type"] == "http":
            headers = dict(scope["headers"])
            auth = headers.get(b"authorization", b"").decode()
            if not (auth.startswith("Bearer ") and auth[7:] == api_key):
                response = Response(
                    "Unauthorized",
                    status_code=401,
                    headers={"WWW-Authenticate": "Bearer"},
                )
                await response(scope, receive, send)
                return
        await self.app(scope, receive, send)
