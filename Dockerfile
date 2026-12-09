# Dockerfile
FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

# ★ CRITICAL: copy .python-version BEFORE uv sync
COPY .python-version ./

# Copy manifests
COPY pyproject.toml uv.lock ./

RUN uv sync --frozen --no-dev

# Copy source files (explicit still)
COPY crawl.py main.py json_report.py models.py scheduler.py graph.py ./
COPY .env.example ./

RUN mkdir -p /app/reports
ENV REPORT_PATH=/app/reports/report.json
ENV PATH="/app/.venv/bin:$PATH"

CMD ["python", "scheduler.py"]
