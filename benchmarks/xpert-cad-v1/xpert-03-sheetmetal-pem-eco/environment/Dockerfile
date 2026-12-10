FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive
ENV LANG=C.UTF-8
ENV LC_ALL=C.UTF-8

RUN apt-get update && apt-get install -y --no-install-recommends \
    file \
    jq \
    poppler-utils \
    libgl1 \
    libglu1-mesa \
    libxrender1 \
    libxext6 \
    libsm6 \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    cadquery==2.5.2 \
    Pillow==11.1.0 \
    pypdf==5.4.0

WORKDIR /workspace
RUN mkdir -p /workspace/cad /workspace/drawings /workspace/output

COPY cad/SM-01.STEP /workspace/cad/
COPY drawings/ECO-SM01-RevB_Drawing.pdf /workspace/drawings/

RUN sha256sum \
    /workspace/cad/SM-01.STEP \
    /workspace/drawings/ECO-SM01-RevB_Drawing.pdf \
    > /etc/loaddata_input_sha256.txt && chmod 444 /etc/loaddata_input_sha256.txt
