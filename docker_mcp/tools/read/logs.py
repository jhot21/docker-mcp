import re
from datetime import datetime, timedelta, timezone

import docker.errors
from fastmcp.exceptions import ToolError

from docker_mcp.docker_client import get_client


def get_logs(
    container_id: str,
    tail: int | None = 100,
    head: int | None = None,
    since: datetime | None = None,
    until: datetime | None = None,
    last_minutes: int | None = None,
    pattern: str | None = None,
    timestamps: bool = True,
) -> str:
    """
    Get logs from a container.

    tail: return the last N lines (default 100). Mutually exclusive with head.
    head: return the first N lines. Mutually exclusive with tail.
    since: return logs after this UTC datetime.
    until: return logs before this UTC datetime.
    last_minutes: convenience for 'logs from the last N minutes'; overrides since.
    pattern: filter lines using Python re regex (falls back to substring on invalid regex).
    timestamps: prefix each line with an RFC3339 timestamp (default True).
    """
    if tail is not None and head is not None:
        raise ToolError("'tail' and 'head' are mutually exclusive")

    client = get_client()
    try:
        container = client.containers.get(container_id)
    except docker.errors.NotFound:
        raise ToolError(f"Container '{container_id}' not found")
    except docker.errors.APIError as e:
        raise ToolError(f"Docker API error: {e.explanation}") from e

    # last_minutes overrides since
    if last_minutes is not None:
        since = datetime.now(timezone.utc) - timedelta(minutes=last_minutes)

    since_ts = int(since.timestamp()) if since else None
    until_ts = int(until.timestamp()) if until else None

    try:
        if head is not None:
            raw = container.logs(
                stdout=True,
                stderr=True,
                timestamps=timestamps,
                since=since_ts,
                until=until_ts,
            )
            lines = raw.decode("utf-8", errors="replace").splitlines()
            lines = lines[:head]
        else:
            raw = container.logs(
                stdout=True,
                stderr=True,
                timestamps=timestamps,
                tail=tail if tail is not None else "all",
                since=since_ts,
                until=until_ts,
            )
            lines = raw.decode("utf-8", errors="replace").splitlines()
    except docker.errors.APIError as e:
        raise ToolError(f"Docker API error: {e.explanation}") from e

    if pattern:
        try:
            regex = re.compile(pattern)
        except re.error:
            regex = re.compile(re.escape(pattern))
        lines = [line for line in lines if regex.search(line)]

    return "\n".join(lines)
