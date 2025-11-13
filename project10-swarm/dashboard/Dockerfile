FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV DATABASE_HOST=db \
    DATABASE_NAME=analytics \
    DATABASE_USER=pipeline \
    LOGGING_CONFIG=/app/logging.ini \
    DASHBOARD_LIMIT=10

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
