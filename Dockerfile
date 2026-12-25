FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.11.32 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/app/.venv \
    PYTHONUNBUFFERED=1
WORKDIR /app

COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-default-groups --no-install-project --no-cache

COPY api ./api
COPY pipeline/config.yaml ./pipeline/config.yaml
COPY data/processed/06_final.parquet data/processed/search_index.parquet data/processed/reverse_index.parquet data/processed/regions.geojson data/processed/hoods.jso[n] ./data/processed/

RUN useradd --create-home --uid 10001 app && chown -R app:app /app
USER app

ENV PATH=/app/.venv/bin:$PATH \
    DATA_DIR=/app/data/processed \
    CONFIG_PATH=/app/pipeline/config.yaml \
    PORT=8000
EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn api.main:app --host 0.0.0.0 --port \"${PORT:-8000}\" --proxy-headers --forwarded-allow-ips='*'"]
