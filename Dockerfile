# Deploy CRM from repo root. Railway can use this without setting Root Directory.
FROM python:3.11-slim

WORKDIR /app

COPY crm-bridge/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY crm-bridge/src/ ./src/

RUN mkdir -p /data
ENV CRM_BRIDGE_DB=/data/lead_responses.db
EXPOSE 8765

WORKDIR /app/src
# -u = unbuffered; run_server.py logs immediately so Railway shows output
CMD ["python", "-u", "run_server.py"]
