FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV FETCH_INTERVAL=300
ENV OUTPUT_DIR="output"
ENV LOG_DIR="logs"

VOLUME ["/app/output", "/app/logs"]

CMD ["python", "scheduler.py"]
