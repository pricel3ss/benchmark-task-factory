FROM python:3.11-slim
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends git curl ripgrep procps \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /workspace
RUN git clone --depth 1 --branch 5.0.6 https://github.com/django/django.git /workspace/django \
    && rm -rf /workspace/django/.git \
    && pip install --no-cache-dir -e /workspace/django pytest
