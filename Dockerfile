FROM python:3.12-slim-bookworm AS build
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN pip install --no-cache-dir uv==0.13.15 && uv sync --locked --no-build --no-dev --no-install-project

FROM python:3.12-slim-bookworm
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH=/app/.venv/bin:$PATH \
    SUPPORT_CONTAINER=1 SUPPORT_DB=/store/support.db SUPPORT_KEY_FILE=/keys/database.key SUPPORT_BACKUPS=/copies
RUN mkdir /store /keys /copies && chown 10001:10001 /store /keys /copies && chmod 700 /store /keys /copies
COPY --from=build /app/.venv /app/.venv
COPY *.py index.html style.css ui.js transfer.js ./
COPY docs/desk.js docs/desk.css docs/catalog.js docs/suggest.js ./docs/
USER 10001:10001
CMD ["python", "app.py"]
