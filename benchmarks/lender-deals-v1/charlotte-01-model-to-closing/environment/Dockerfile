FROM python:3.11-slim-bookworm

# LibreOffice is pinned to the build the answer key was validated on. Do not swap in the distro package.
# The same version is installed on x86-64 (cloud runners) and on ARM (Apple Silicon Docker), each by checksum.
ARG LO_VERSION=26.8.3.1
ARG LO_SHA256_X86_64=e7cd3538e85818ff9dd9bb65386769fde927011242aace5a144989f4000dcabf
ARG LO_SHA256_AARCH64=378a0766e4a815a5a96fb7473f346d072e23e3cc28606bdc8cd6f834cfaa14db
RUN apt-get update && apt-get install -y --no-install-recommends \
      curl ca-certificates poppler-utils \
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
    # The desktop-menu package writes its own /etc/mime.types. Debian's media-types package then stops at a
    # prompt, which breaks any later apt-get install, including the one an agent harness runs to set itself up.
    && rm -f /tmp/lo/DEBS/*debian-menus*.deb \
    && dpkg -i /tmp/lo/DEBS/*.deb \
    && ln -s "$(ls -d /opt/libreoffice*/program | head -1)/soffice" /usr/bin/soffice \
    && rm -rf /tmp/lo /tmp/lo.tar.gz /var/lib/apt/lists/*

# Every Python package is pinned, including the ones pandas and openpyxl pull in.
RUN pip install --no-cache-dir pymupdf==1.24.10 PyMuPDFb==1.24.10 openpyxl==3.1.5 et-xmlfile==2.0.0 xlrd==2.0.1 \
      pandas==2.2.3 numpy==2.4.6 python-dateutil==4.0.0 pytz==2026.6 tzdata==2026.6

COPY tools/xl /opt/xl
RUN printf '#!/bin/sh\nexec python3 /opt/xl/xl.py "$@"\n' > /usr/local/bin/xl && chmod +x /usr/local/bin/xl

WORKDIR /workspace
COPY tools/README.md /workspace/tools/README.md
COPY deal/ /workspace/deal/
