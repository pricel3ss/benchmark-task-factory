FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    jq \
    ripgrep \
    procps \
    sqlite3 \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

COPY ci_platform /workspace/ci_platform
COPY stack.sh /workspace/stack.sh
RUN chmod +x /workspace/stack.sh

RUN python3 -m venv /opt/app-venv \
    && /opt/app-venv/bin/pip install --no-cache-dir --upgrade pip \
    && /opt/app-venv/bin/pip install --no-cache-dir -r /workspace/ci_platform/requirements.txt

RUN python3 -m venv /opt/verifier-venv \
    && /opt/verifier-venv/bin/pip install --no-cache-dir --upgrade pip \
    && /opt/verifier-venv/bin/pip install --no-cache-dir requests httpx

ENV PATH="/opt/app-venv/bin:${PATH}" \
    PYTHONPATH="/workspace/ci_platform"

RUN /opt/app-venv/bin/python -m seed.seed_data

EXPOSE 8000 8001

CMD ["sleep", "infinity"]
