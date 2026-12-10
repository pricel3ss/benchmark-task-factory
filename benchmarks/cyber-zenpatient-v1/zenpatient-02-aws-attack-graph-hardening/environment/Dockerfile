FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    git \
    jq \
    ripgrep \
    unzip \
    && pip install --no-cache-dir python-hcl2==4.3.5 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace
COPY assets/ /tmp/assets/

RUN unzip -q /tmp/assets/terraform-zenpatient-aws.zip -d /tmp/tf_extract \
    && mv /tmp/tf_extract/terraform-zenpatient-aws /workspace/terraform-zenpatient-aws \
    && rm -rf /tmp/tf_extract /tmp/assets
