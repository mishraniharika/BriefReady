FROM node:24-bookworm-slim AS frontend
WORKDIR /app/web
COPY web/package*.json ./
RUN npm ci
COPY web ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --system appuser && chown appuser /app
COPY briefready briefready
COPY api api
COPY migrations migrations
COPY alembic.ini .
COPY --from=frontend /app/web/dist web/dist
USER appuser
EXPOSE 8100
CMD ["sh","-c","alembic upgrade head && exec uvicorn api.index:app --host 0.0.0.0 --port ${PORT:-8100} --no-access-log"]
