FROM ghcr.io/astral-sh/uv:0.9.17 AS uv

FROM python:3.13-slim
# Reflex downloads its JavaScript runtime with these.
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl unzip \
    && rm -rf /var/lib/apt/lists/*
COPY --from=uv /uv /usr/local/bin/uv
RUN useradd --create-home app && install -d -o app -g app /app
USER app
WORKDIR /app
COPY --chown=app:app pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY --chown=app:app . .
# Download the frontend packages now, so that starting does not wait for them.
RUN uv run --no-sync reflex export --frontend-only --no-zip
EXPOSE 8000
CMD ["uv", "run", "--no-sync", "reflex", "run", "--env", "prod", "--single-port", "--backend-port", "8000"]
