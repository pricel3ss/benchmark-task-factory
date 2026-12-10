FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    git ca-certificates ripgrep \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

RUN git clone --depth 1 --branch 3.0.2 https://github.com/pallets/werkzeug.git /workspace/werkzeug \
    && rm -rf /workspace/werkzeug/.git

RUN pip install --no-cache-dir -e /workspace/werkzeug markupsafe pytest ephemeral-port-reserve

CMD ["sleep", "infinity"]
