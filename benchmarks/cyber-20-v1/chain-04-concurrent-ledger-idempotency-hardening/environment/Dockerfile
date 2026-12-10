FROM python:3.11-slim
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends curl jq ripgrep procps sqlite3 \
    && pip install --no-cache-dir fastapi==0.115.6 uvicorn==0.32.1 requests==2.32.3 PyJWT==2.9.0 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /workspace
COPY ledger/ /workspace/ledger/
COPY stack.sh /workspace/stack.sh
RUN chmod +x /workspace/stack.sh
