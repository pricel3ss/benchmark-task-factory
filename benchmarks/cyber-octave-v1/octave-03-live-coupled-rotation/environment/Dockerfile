FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    jq \
    sqlite3 \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir bcrypt==4.2.1 requests==2.32.3

WORKDIR /workspace
COPY workspace/ /workspace/
RUN python3 /workspace/scripts/init_dbs.py
