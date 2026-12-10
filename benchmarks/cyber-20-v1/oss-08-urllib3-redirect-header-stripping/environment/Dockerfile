FROM python:3.11-slim
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends git curl ripgrep procps \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /workspace
RUN git clone --depth 1 --branch 2.0.6 https://github.com/urllib3/urllib3.git /workspace/urllib3 \
    && rm -rf /workspace/urllib3/.git \
    && pip install --no-cache-dir hatchling hatch-vcs editables pytest \
    && pip install --no-cache-dir --no-build-isolation -e /workspace/urllib3
