import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.requests import Request

from docker_mcp.auth import BearerAuthMiddleware
from docker_mcp.server import TOOLS_METADATA, mcp

_BASE = Path(__file__).parent.parent
_templates = Jinja2Templates(directory=str(_BASE / "templates"))


def create_app() -> FastAPI:
    # FastMCP sub-app with path="/mcp"; mount the whole sub-app at "/" so
    # clients connect to /mcp/ while the FastAPI routes handle /, /health, etc.
    mcp_asgi = mcp.http_app(path="/mcp")

    app = FastAPI(
        title="docker-mcp",
        docs_url=None,
        redoc_url=None,
        lifespan=mcp_asgi.lifespan,
    )

    app.mount("/static", StaticFiles(directory=str(_BASE / "static")), name="static")
    app.mount("/mcp", BearerAuthMiddleware(mcp_asgi))

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.get("/api/tools")
    def api_tools() -> list:
        return TOOLS_METADATA

    @app.get("/", response_class=HTMLResponse)
    def landing(request: Request) -> HTMLResponse:
        return _templates.TemplateResponse(
            request,
            "index.html",
            {
                "port": os.getenv("PORT", "8000"),
                "auth_enabled": bool(os.getenv("MCP_API_KEY")),
            },
        )

    return app


app = create_app()
