FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive
ENV LANG=C.UTF-8
ENV LC_ALL=C.UTF-8

RUN apt-get update && apt-get install -y --no-install-recommends \
    file \
    jq \
    antiword \
    fonts-noto-cjk \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    ezdxf==1.4.5 \
    xlrd==2.0.2 \
    matplotlib==3.10.1 \
    Pillow==11.1.0

WORKDIR /workspace
RUN mkdir -p /workspace/drawings /workspace/change_request /workspace/designer_response /workspace/output

COPY drawings/T4-sprinkler_original-approved_2020-04.dxf.gz /workspace/drawings/
RUN gunzip /workspace/drawings/T4-sprinkler_original-approved_2020-04.dxf.gz

COPY change_request/ /workspace/change_request/
COPY designer_response/ /workspace/designer_response/

RUN sha256sum \
    /workspace/drawings/T4-sprinkler_original-approved_2020-04.dxf \
    /workspace/change_request/contractor-letter_PRJA-2022-002_sprinklers.doc \
    /workspace/designer_response/design-review-record_above-ground_round-2_2020-08-30.xls \
    > /etc/loaddata_input_sha256.txt && chmod 444 /etc/loaddata_input_sha256.txt
