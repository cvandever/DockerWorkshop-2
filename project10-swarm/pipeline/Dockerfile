FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV FETCH_INTERVAL=180 \
    DATABASE_HOST=db \
    DATABASE_NAME=analytics \
    DATABASE_USER=pipeline \
    LOGGING_CONFIG=/app/logging.ini

CMD ["python", "scheduler.py"]
