FROM python:3.11-slim-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends \
      poppler-utils ca-certificates \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
      pymupdf==1.24.10 PyMuPDFb==1.24.10 pypdf==4.3.1 \
      openpyxl==3.1.5 et-xmlfile==2.0.0 xlrd==2.0.1 \
      python-docx==1.1.2 lxml==5.3.0 \
      pandas==2.2.3 numpy==2.1.2 python-dateutil==2.9.0.post0

WORKDIR /workspace
COPY deal/ /workspace/deal/
RUN mkdir -p /workspace/deliverables \
    && find /workspace/deal -type f -exec sha256sum {} + | sort > /etc/loaddata_input_sha256.txt
