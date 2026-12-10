FROM python:3.11-slim
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends redis-server curl jq ripgrep procps \
    && pip install --no-cache-dir fastapi==0.115.6 uvicorn==0.32.1 redis==5.2.0 requests==2.32.3 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /workspace
COPY app/ /workspace/app/
COPY generate_logs.py /tmp/generate_logs.py
COPY stack.sh /workspace/stack.sh
RUN chmod +x /workspace/stack.sh \
    && python3 /tmp/generate_logs.py \
    && rm -f /tmp/generate_logs.py
