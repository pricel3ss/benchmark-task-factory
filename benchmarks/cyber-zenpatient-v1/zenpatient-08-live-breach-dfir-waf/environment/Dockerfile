FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    jq \
    nginx \
    procps \
    ripgrep \
    unzip \
    && pip install --no-cache-dir requests==2.32.3 \
    && rm -rf /var/lib/apt/lists/* \
    && rm -f /etc/nginx/sites-enabled/default

WORKDIR /workspace
COPY assets/ /tmp/assets/

RUN mkdir -p /workspace/forensics/cloudwatch-full /workspace/forensics/cloudwatch-metrics /opt/upstream \
    && cp /tmp/assets/cloudwatch-full/*-events.ndjson.gz /workspace/forensics/cloudwatch-full/ \
    && cp /tmp/assets/metrics-hourly.csv /workspace/forensics/cloudwatch-metrics/metrics-hourly.csv \
    && unzip -q /tmp/assets/healthspan-insights-source.zip -d /workspace \
    && cp /tmp/assets/upstream.py /opt/upstream/upstream.py \
    && cp /tmp/assets/insights.conf /etc/nginx/conf.d/insights.conf \
    && cp /tmp/assets/waf.sh /workspace/waf.sh \
    && chmod +x /workspace/waf.sh /opt/upstream/upstream.py \
    && rm -rf /tmp/assets
