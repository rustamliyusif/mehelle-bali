FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PROJECT_ENVIRONMENT=/app/.venv
WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-default-groups --no-install-project

COPY api ./api
COPY pipeline/config.yaml ./pipeline/config.yaml
COPY data/processed/06_final.parquet data/processed/search_index.parquet ./data/processed/

ENV DATA_DIR=/app/data/processed CONFIG_PATH=/app/pipeline/config.yaml PORT=8000
EXPOSE 8000
CMD ["sh", "-c", "/app/.venv/bin/uvicorn api.main:app --host 0.0.0.0 --port ${PORT}"]
