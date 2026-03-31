import pytest
from fastmcp import Client


@pytest.mark.asyncio
async def test_all_tools_registered():
    from docker_mcp.server import mcp

    async with Client(mcp) as client:
        tools = await client.list_tools()
    names = {t.name for t in tools}
    assert names == {"list_containers", "get_container", "get_logs"}


@pytest.mark.asyncio
async def test_tools_have_read_only_hint():
    from docker_mcp.server import mcp

    async with Client(mcp) as client:
        tools = await client.list_tools()
    for tool in tools:
        assert tool.annotations is not None
        assert tool.annotations.readOnlyHint is True


def test_tools_metadata_exported():
    from docker_mcp.server import TOOLS_METADATA

    assert isinstance(TOOLS_METADATA, list)
    assert len(TOOLS_METADATA) == 3
    names = {t["name"] for t in TOOLS_METADATA}
    assert names == {"list_containers", "get_container", "get_logs"}


def test_tools_metadata_has_parameters():
    from docker_mcp.server import TOOLS_METADATA

    meta = {t["name"]: t for t in TOOLS_METADATA}
    assert "container_id" in meta["get_container"]["parameters"]
    assert "tail" in meta["get_logs"]["parameters"]
    assert meta["get_logs"]["parameters"]["timestamps"]["default"] is True
