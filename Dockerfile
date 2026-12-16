FROM python:3.12-slim-bookworm AS build
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN pip install --no-cache-dir uv==0.13.15 && uv sync --locked --no-build --no-dev --no-install-project

FROM build AS verify
RUN uv sync --locked --all-extras --no-build --no-dev --no-install-project

FROM build AS mcp-build
RUN uv sync --locked --extra mcp --no-build --no-dev --no-install-project

FROM python:3.12-slim-bookworm AS mcp
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY --from=mcp-build /app/.venv /app/.venv
COPY bridge.py ./
COPY docs/catalog.js ./docs/
USER 10001:10001
CMD ["/app/.venv/bin/python", "bridge.py"]

FROM build AS desk-build
ARG INSTALL_STRANDS=0
RUN if [ "$INSTALL_STRANDS" = 1 ]; then uv sync --locked --extra strands --extra sharing --no-build --no-dev --no-install-project; fi

FROM python:3.12-slim-bookworm AS desk
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH=/app/.venv/bin:$PATH \
    SUPPORT_CONTAINER=1 SUPPORT_DB=/store/support.db SUPPORT_KEY_FILE=/keys/database.key SUPPORT_BACKUPS=/copies
RUN mkdir /store /keys /copies && chown 10001:10001 /store /keys /copies && chmod 700 /store /keys /copies
COPY --from=desk-build /app/.venv /app/.venv
COPY *.py index.html style.css ui.js transfer.js ./
COPY docs/language.js docs/desk.js docs/desk.css docs/catalog.js docs/suggest.js ./docs/
USER 10001:10001
CMD ["python", "app.py"]
