FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    jq \
    ripgrep \
    gzip \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace
COPY evidence/ /workspace/evidence/
