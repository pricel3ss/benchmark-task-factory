FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive
ENV LANG=C.UTF-8
ENV LC_ALL=C.UTF-8

RUN apt-get update && apt-get install -y --no-install-recommends \
    antiword \
    catdoc \
    file \
    jq \
    fonts-noto-cjk \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    ezdxf==1.4.5 \
    xlrd==2.0.2 \
    matplotlib==3.10.1 \
    Pillow==11.1.0

WORKDIR /workspace
RUN mkdir -p /workspace/drawings /workspace/change_requests /workspace/designer_response /workspace/output

COPY drawings/site-water_original-approved_2020-01.dxf.gz /workspace/drawings/
RUN gunzip /workspace/drawings/site-water_original-approved_2020-01.dxf.gz

COPY change_requests/ /workspace/change_requests/
COPY designer_response/ /workspace/designer_response/

RUN sha256sum \
    /workspace/drawings/site-water_original-approved_2020-01.dxf \
    /workspace/change_requests/contractor-letter_PRJA-2021-001_hydrant-main-size.doc \
    /workspace/change_requests/contractor-letter_PRJA-2021-002_pipe-materials.doc \
    /workspace/designer_response/design-review-record_above-ground_round-2_2020-08-30.xls \
    > /etc/loaddata_input_sha256.txt && chmod 444 /etc/loaddata_input_sha256.txt
