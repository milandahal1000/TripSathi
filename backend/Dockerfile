FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN groupadd --system tripsathi \
    && useradd --system --gid tripsathi --create-home tripsathi

COPY pyproject.toml uv.lock ./
RUN pip install --no-cache-dir uv==0.13.10
RUN UV_HTTP_TIMEOUT=600 uv sync --frozen --no-dev \
    && chown -R tripsathi:tripsathi /app

COPY --chown=tripsathi:tripsathi app ./app
COPY --chown=tripsathi:tripsathi alembic.ini ./alembic.ini
COPY --chown=tripsathi:tripsathi alembic ./alembic
COPY --chown=tripsathi:tripsathi entrypoint.sh ./entrypoint.sh
RUN install -d -o tripsathi -g tripsathi /app/index

EXPOSE 8000
USER tripsathi
ENTRYPOINT ["/bin/sh", "/app/entrypoint.sh"]
