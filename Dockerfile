# syntax=docker/dockerfile:1

# ── Builder ────────────────────────────────────────────────────────────────────
FROM python:3.12-slim AS builder

WORKDIR /app

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Copy dependency files and install (no dev deps, frozen lockfile, skip project install)
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# ── Runtime ────────────────────────────────────────────────────────────────────
FROM python:3.12-slim AS runtime

WORKDIR /app

# Non-root user
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Copy virtualenv and application
COPY --from=builder /app/.venv /app/.venv
COPY docker_mcp/ ./docker_mcp/
COPY templates/ ./templates/
COPY static/ ./static/

# Add venv to PATH
ENV PATH="/app/.venv/bin:$PATH"

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

# Use shell form so env vars (HOST, LOG_LEVEL) expand at runtime.
# PORT is intentionally hardcoded to 8000 inside the container;
# map to a different host port via compose: "${PORT:-8000}:8000"
CMD ["sh", "-c", \
     "uvicorn docker_mcp.app:app --host ${HOST:-0.0.0.0} --port 8000 --log-level ${LOG_LEVEL:-info}"]
