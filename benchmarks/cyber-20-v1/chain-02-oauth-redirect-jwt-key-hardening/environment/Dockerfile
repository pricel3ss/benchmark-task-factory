FROM python:3.11-slim
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends curl jq ripgrep procps openssl \
    && pip install --no-cache-dir fastapi==0.115.6 uvicorn==0.32.1 requests==2.32.3 PyJWT==2.9.0 cryptography==43.0.3 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /workspace
RUN mkdir -p /workspace/keys \
    && openssl genrsa -out /workspace/keys/idp_private.pem 2048 2>/dev/null \
    && openssl rsa -in /workspace/keys/idp_private.pem -pubout -out /workspace/keys/idp_public.pem 2>/dev/null
COPY idp/ /workspace/idp/
COPY api/ /workspace/api/
COPY stack.sh /workspace/stack.sh
RUN chmod +x /workspace/stack.sh
