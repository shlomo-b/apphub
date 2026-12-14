FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .

# hadolint ignore=DL3005,DL3008
RUN apt-get update -y \
    && apt-get upgrade -y \
    && pip install --no-cache-dir -r requirements.txt \
    && rm -rf /var/lib/apt/lists/*

COPY app ./app
RUN adduser --disabled-password --gecos "" appuser --uid 1000 \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 80

CMD ["uvicorn", "app.backup_main:app", "--host", "0.0.0.0", "--port", "80"]
