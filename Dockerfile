FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    KOL_PROJECT_ROOT=/app \
    KOL_AGENT_HOST=0.0.0.0 \
    PORT=8080 \
    KOL_AGENT_ENGINE=openai \
    KOL_AGENT_MODEL=gpt-6.1-sol

COPY pyproject.toml uv.lock README.md ./
COPY src ./src

RUN uv sync --locked --no-dev --no-editable

COPY agent ./agent

EXPOSE 8080

CMD ["/app/.venv/bin/kolproject-agent-serve"]
