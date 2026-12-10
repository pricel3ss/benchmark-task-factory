FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive
ENV LANG=C.UTF-8
ENV LC_ALL=C.UTF-8

RUN apt-get update && apt-get install -y --no-install-recommends \
    poppler-utils \
    jq \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    pymupdf==1.25.5 \
    Pillow==11.1.0

WORKDIR /workspace
RUN mkdir -p /workspace/drawings /workspace/output

COPY drawings/ /workspace/drawings/

RUN sha256sum \
    /workspace/drawings/201007-S-003.pdf \
    /workspace/drawings/201007-M-200.pdf \
    /workspace/drawings/201007-M-211.pdf \
    > /etc/loaddata_input_sha256.txt && chmod 444 /etc/loaddata_input_sha256.txt
