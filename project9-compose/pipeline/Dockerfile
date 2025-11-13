FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV FETCH_INTERVAL=180
ENV DB_DSN="postgresql://pipeline:pipeline@db:5432/analytics"

CMD ["python", "scheduler.py"]
