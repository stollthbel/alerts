FROM python:3.12-slim

WORKDIR /app

COPY relay/requirements.txt relay/requirements.txt
RUN pip install --no-cache-dir -r relay/requirements.txt

COPY relay relay

ENV PORT=8080
EXPOSE 8080

# Secrets (SHARED_SECRET, DISCORD_WEBHOOK_URL) come from the host's env at runtime.
CMD ["sh", "-c", "uvicorn relay.app:app --host 0.0.0.0 --port ${PORT}"]
