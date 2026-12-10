FROM python:3.11-slim
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends git curl ripgrep procps \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /workspace
RUN git clone --depth 1 --branch v3.9.1 https://github.com/aio-libs/aiohttp.git /workspace/aiohttp \
    && rm -rf /workspace/aiohttp/.git \
    && AIOHTTP_NO_EXTENSIONS=1 pip install --no-cache-dir --no-build-isolation -e /workspace/aiohttp pytest requests
