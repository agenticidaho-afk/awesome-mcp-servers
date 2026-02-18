# CRM HTTP server (chat + dashboard + API). Run in cloud for 24/7 access.
FROM python:3.11-slim

WORKDIR /app

# Copy only what the CRM needs
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/

# Persistent data: mount a volume at /data so leads survive restarts
RUN mkdir -p /data
ENV CRM_BRIDGE_DB=/data/lead_responses.db
# Cloud hosts set PORT; we fall back to CRM_HTTP_PORT or 8765
EXPOSE 8765

WORKDIR /app/src
# Use run_server.py so logs appear immediately (even if import fails)
CMD ["python", "-u", "run_server.py"]
