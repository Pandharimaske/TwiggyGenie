FROM python:3.11-slim
WORKDIR /app
RUN pip install --no-cache-dir uv

COPY backend/pyproject.toml backend/uv.lock backend/README.md ./
COPY backend/src ./src
RUN uv sync --frozen --no-dev --no-editable

# The host sets PORT. The database is seeded from a developer machine, not here.
CMD ["sh", "-c", "/app/.venv/bin/uvicorn twiggy.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
