FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    jq \
    nginx \
    procps \
    ripgrep \
    sqlite3 \
    && rm -rf /var/lib/apt/lists/* \
    && rm -f /etc/nginx/sites-enabled/default

RUN python3 -m venv /opt/verifier-venv \
    && /opt/verifier-venv/bin/pip install --no-cache-dir requests==2.32.3

WORKDIR /workspace

COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt \
    && rm -f /tmp/requirements.txt

COPY app/ /workspace/app/
COPY waf.conf /etc/nginx/conf.d/waf.conf
COPY stack.sh /workspace/stack.sh
COPY generate_logs.py /tmp/generate_logs.py

RUN chmod +x /workspace/stack.sh \
    && mkdir -p /workspace/data /workspace/logs /var/log/nginx \
    && PYTHONPATH=/workspace python3 -m app.db.schema \
    && python3 /tmp/generate_logs.py \
    && rm -f /tmp/generate_logs.py \
    && nginx -t

EXPOSE 8080
