FROM node:22-bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        git \
        python3 \
        ripgrep \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

RUN git clone --depth 1 --branch 4.19.1 https://github.com/expressjs/express.git /workspace/express \
    && rm -rf /workspace/express/.git \
    && cd /workspace/express \
    && npm install --no-audit --no-fund
