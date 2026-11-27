FROM python:3.14 AS builder

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
    postgresql-client \
    curl \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Set work directory
WORKDIR /app

RUN curl --proto '=https' --tlsv1.2 -LsSf https://github.com/astral-sh/uv/releases/download/0.13.10/uv-installer.sh | sh

# Install Python dependencies exactly as locked, without the dev group.
# psycopg[c] is compiled here against libpq-dev; the runtime image only needs libpq5.
COPY pyproject.toml uv.lock /app/
RUN /root/.local/bin/uv sync --frozen --no-dev --no-install-project

FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
    curl libpq5 libmagic1 \
    && rm -rf /var/lib/apt/lists/*


WORKDIR /app

COPY --from=builder /app/.venv/ /app/.venv/
COPY --from=builder /app/uv.lock /app/
COPY neuesvomtage/ /app/
COPY entrypoint.sh /app/

EXPOSE 8080
RUN chmod +x /app/entrypoint.sh
ENTRYPOINT ["/app/entrypoint.sh"]
