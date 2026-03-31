import inspect
from typing import get_type_hints

from fastmcp import FastMCP

from docker_mcp.tools.read.containers import get_container, list_containers
from docker_mcp.tools.read.logs import get_logs

mcp = FastMCP(
    name="docker-mcp",
    instructions=(
        "Provides read-only access to Docker containers and logs. "
        "Use list_containers to discover running containers, get_container for full details "
        "(ports, networks, env vars, mounts), and get_logs to fetch container output."
    ),
)

_READ_ONLY = {"readOnlyHint": True}

mcp.tool(annotations=_READ_ONLY)(list_containers)
mcp.tool(annotations=_READ_ONLY)(get_container)
mcp.tool(annotations=_READ_ONLY)(get_logs)


def _build_param_meta(fn) -> dict:
    """Build a parameter metadata dict from a function's signature and type hints."""
    hints = get_type_hints(fn)
    sig = inspect.signature(fn)
    result = {}
    for name, param in sig.parameters.items():
        hint = hints.get(name, "any")
        result[name] = {
            "type": getattr(hint, "__name__", str(hint)),
            "required": param.default is inspect.Parameter.empty,
            "default": None if param.default is inspect.Parameter.empty else param.default,
        }
    return result


TOOLS_METADATA: list[dict] = [
    {
        "name": fn.__name__,
        "description": (fn.__doc__ or "").strip(),
        "parameters": _build_param_meta(fn),
        "annotations": _READ_ONLY,
    }
    for fn in (list_containers, get_container, get_logs)
]
