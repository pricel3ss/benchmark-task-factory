FROM python:3.11-slim
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends git curl ripgrep procps \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /workspace
RUN git clone --depth 1 --branch 0.39.2 https://github.com/encode/starlette.git /workspace/starlette \
    && rm -rf /workspace/starlette/.git \
    && pip install --no-cache-dir -e /workspace/starlette python-multipart httpx pytest anyio
