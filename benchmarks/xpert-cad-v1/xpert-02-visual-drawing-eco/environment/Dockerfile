FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive
ENV LANG=C.UTF-8
ENV LC_ALL=C.UTF-8

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglu1-mesa \
    libxrender1 \
    libxcursor1 \
    libxft2 \
    libxinerama1 \
    libxi6 \
    poppler-utils \
    jq \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    cadquery-ocp==7.9.3.1.1 \
    cadquery==2.8.0 \
    pymupdf==1.25.5 \
    Pillow==11.1.0

WORKDIR /workspace
RUN mkdir -p /workspace/cad/ASM-LIN-A064 /workspace/output/ASM-LIN-A064

COPY cad/ASM-LIN-A064/ /workspace/cad/ASM-LIN-A064/

RUN sha256sum \
    /workspace/cad/ASM-LIN-A064/LIN-A064-P01.STEP \
    /workspace/cad/ASM-LIN-A064/LIN-A064-P02.STEP \
    /workspace/cad/ASM-LIN-A064/LIN-A064-P03.STEP \
    /workspace/cad/ASM-LIN-A064/LIN-A064-P04.STEP \
    /workspace/cad/ASM-LIN-A064/LIN-A064-P04B.STEP \
    /workspace/cad/ASM-LIN-A064/LIN-A064-P14.STEP \
    /workspace/cad/ASM-LIN-A064/LIN-A064-P14B.STEP \
    /workspace/cad/ASM-LIN-A064/LIN-A064-P15.STEP \
    /workspace/cad/ASM-LIN-A064/bom.csv \
    /workspace/cad/ASM-LIN-A064/ECO-LIN-A064-05_RevC_Drawing.pdf \
    > /etc/loaddata_input_sha256.txt && chmod 444 /etc/loaddata_input_sha256.txt
