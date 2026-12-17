
FROM python:3.13-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/backend \
    AQUASMART_DATA_SOURCE=local \
    AQUASMART_LOCAL_DATA_DIR=/app/.aquasmart

RUN addgroup --system aquasmart \
    && adduser --system --ingroup aquasmart aquasmart \
    && mkdir -p /app/.aquasmart \
    && chown -R aquasmart:aquasmart /app

COPY backend/requirements-dev.txt ./requirements-dev.txt

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements-dev.txt

COPY --chown=aquasmart:aquasmart backend/app ./backend/app

COPY --chown=aquasmart:aquasmart database/seeds/001_demo_data.sql ./database/seeds/001_demo_data.sql

USER aquasmart

EXPOSE 8000

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
