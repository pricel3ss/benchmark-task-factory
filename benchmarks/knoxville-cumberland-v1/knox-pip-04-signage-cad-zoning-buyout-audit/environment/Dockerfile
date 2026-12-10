FROM python:3.11-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive
ENV LANG=C.UTF-8
ENV LC_ALL=C.UTF-8

RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates \
      file \
      jq \
      poppler-utils \
      tesseract-ocr \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
      pymupdf==1.24.10 \
      PyMuPDFb==1.24.10 \
      pypdf==5.4.0 \
      openpyxl==3.1.5 \
      et-xmlfile==2.0.0 \
      python-docx==1.1.2 \
      ezdxf==1.3.5 \
      Pillow==11.1.0 \
      pytesseract==0.3.13

WORKDIR /workspace
RUN mkdir -p /workspace/dataroom /workspace/output

COPY dataroom/ /workspace/dataroom/

RUN find /workspace/dataroom -type f -exec sha256sum {} + | sort > /etc/loaddata_input_sha256.txt \
    && chmod 444 /etc/loaddata_input_sha256.txt
