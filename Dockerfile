FROM docker.io/library/node:22-bookworm-slim AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM docker.io/library/python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/minilm.py ./
RUN python minilm.py
COPY backend/*.py backend/alembic.ini ./
COPY backend/data/*.json ./data/
COPY backend/migrations/env.py ./migrations/
COPY backend/migrations/versions/*.py ./migrations/versions/
COPY --from=frontend /app/frontend/dist /app/frontend/dist
USER 10001:10001
EXPOSE 8080
CMD ["sh", "-c", "exec uvicorn production:app --host 0.0.0.0 --port \"${PORT:-8080}\""]
