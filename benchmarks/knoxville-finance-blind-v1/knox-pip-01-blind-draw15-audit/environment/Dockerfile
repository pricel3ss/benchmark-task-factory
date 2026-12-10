FROM python:3.11-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive
ENV LANG=C.UTF-8
ENV LC_ALL=C.UTF-8

ARG LO_VERSION=26.8.3.1
ARG LO_SHA256_X86_64=e7cd3538e85818ff9dd9bb65386769fde927011242aace5a144989f4000dcabf
ARG LO_SHA256_AARCH64=378a0766e4a815a5a96fb7473f346d072e23e3cc28606bdc8cd6f834cfaa14db
RUN apt-get update && apt-get install -y --no-install-recommends \
      curl ca-certificates file jq poppler-utils tesseract-ocr \
      libxinerama1 libdbus-1-3 libcups2 libcairo2 libsm6 libice6 libx11-6 libx11-xcb1 libxext6 libxrender1 \
      libxrandr2 libxslt1.1 libnss3 libnspr4 libfontconfig1 libfreetype6 libglib2.0-0 libgl1 fonts-liberation fonts-dejavu-core \
    && case "$(dpkg --print-architecture)" in \
         amd64) lo_dir=x86_64;  lo_file=x86-64;  lo_sha="${LO_SHA256_X86_64}" ;; \
         arm64) lo_dir=aarch64; lo_file=aarch64; lo_sha="${LO_SHA256_AARCH64}" ;; \
         *) echo "no pinned LibreOffice build for $(dpkg --print-architecture)" >&2; exit 1 ;; \
       esac \
    && curl -fsSL -o /tmp/lo.tar.gz "https://downloadarchive.documentfoundation.org/libreoffice/old/${LO_VERSION}/deb/${lo_dir}/LibreOffice_${LO_VERSION}_Linux_${lo_file}_deb.tar.gz" \
    && echo "${lo_sha}  /tmp/lo.tar.gz" | sha256sum -c - \
    && mkdir /tmp/lo && tar -xzf /tmp/lo.tar.gz -C /tmp/lo --strip-components=1 \
    && rm -f /tmp/lo/DEBS/*debian-menus*.deb \
    && dpkg -i /tmp/lo/DEBS/*.deb \
    && ln -s "$(ls -d /opt/libreoffice*/program | head -1)/soffice" /usr/bin/soffice \
    && rm -rf /tmp/lo /tmp/lo.tar.gz /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
      pymupdf==1.24.10 \
      PyMuPDFb==1.24.10 \
      pypdf==5.4.0 \
      openpyxl==3.1.5 \
      et-xmlfile==2.0.0 \
      xlrd==2.0.1 \
      python-docx==1.1.2 \
      Pillow==11.1.0 \
      pytesseract==0.3.13

COPY tools/xl /opt/xl
RUN printf '#!/bin/sh\nexec python3 /opt/xl/xl.py "$@"\n' > /usr/local/bin/xl && chmod +x /usr/local/bin/xl

WORKDIR /workspace
RUN mkdir -p /workspace/dataroom /workspace/tools /workspace/output

COPY tools/README.md /workspace/tools/README.md
COPY dataroom_parts/part_aa /tmp/dataroom_parts/part_aa
COPY dataroom_parts/part_ab /tmp/dataroom_parts/part_ab
COPY dataroom_parts/part_ac /tmp/dataroom_parts/part_ac
COPY dataroom_parts/part_ad /tmp/dataroom_parts/part_ad
COPY dataroom_parts/part_ae /tmp/dataroom_parts/part_ae
COPY dataroom_parts/part_af /tmp/dataroom_parts/part_af
COPY dataroom_parts/part_ag /tmp/dataroom_parts/part_ag
COPY dataroom_parts/part_ah /tmp/dataroom_parts/part_ah
COPY dataroom_parts/part_ai /tmp/dataroom_parts/part_ai
COPY dataroom_parts/part_aj /tmp/dataroom_parts/part_aj
COPY dataroom_parts/part_ak /tmp/dataroom_parts/part_ak
COPY dataroom_parts/part_al /tmp/dataroom_parts/part_al
COPY dataroom_parts/part_am /tmp/dataroom_parts/part_am
COPY dataroom_parts/part_an /tmp/dataroom_parts/part_an
COPY dataroom_parts/part_ao /tmp/dataroom_parts/part_ao
COPY dataroom_parts/part_ap /tmp/dataroom_parts/part_ap

RUN cat /tmp/dataroom_parts/part_* | tar -xzf - -C /workspace/dataroom \
    && rm -rf /tmp/dataroom_parts \
    && find /workspace/dataroom -type f -exec sha256sum {} + | sort > /etc/loaddata_input_sha256.txt \
    && chmod 444 /etc/loaddata_input_sha256.txt
