FROM python:3.11-slim
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends git curl ripgrep procps \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /workspace
RUN git clone --depth 1 --branch v6.4.1 https://github.com/tornadoweb/tornado.git /workspace/tornado \
    && rm -rf /workspace/tornado/.git \
    && pip install --no-cache-dir -e /workspace/tornado pytest
