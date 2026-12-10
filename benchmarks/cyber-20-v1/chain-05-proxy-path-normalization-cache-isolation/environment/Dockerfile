FROM python:3.11-slim
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends nginx curl jq ripgrep procps \
    && pip install --no-cache-dir fastapi==0.115.6 uvicorn==0.32.1 requests==2.32.3 \
    && rm -rf /var/lib/apt/lists/* /etc/nginx/sites-enabled/default
WORKDIR /workspace
COPY service/ /workspace/service/
COPY app.conf /etc/nginx/conf.d/app.conf
COPY stack.sh /workspace/stack.sh
RUN chmod +x /workspace/stack.sh && mkdir -p /var/cache/nginx/app_cache
