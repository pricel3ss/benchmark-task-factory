FROM mongo:7.0.17

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    git \
    gnupg \
    jq \
    procps \
    redis-server \
    ripgrep \
    unzip \
    build-essential \
    && mkdir -p /etc/apt/keyrings \
    && curl -fsSL https://deb.nodesource.com/gpgkey/nodesource-repo.gpg.key | gpg --dearmor -o /etc/apt/keyrings/nodesource.gpg \
    && echo "deb [signed-by=/etc/apt/keyrings/nodesource.gpg] https://deb.nodesource.com/node_24.x nodistro main" > /etc/apt/sources.list.d/nodesource.list \
    && apt-get update && apt-get install -y --no-install-recommends nodejs \
    && curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR=/usr/local/bin sh \
    && uv python install 3.11 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace
COPY assets/ /tmp/assets/

# Clone full 3,346-commit production zenpatient-api git bundle and replay 12 recent commits
RUN mkdir -p /workspace/mongo_data \
    && git clone -q /tmp/assets/zenpatient-api.bundle /workspace/zenpatient-api \
    && cd /workspace/zenpatient-api \
    && git checkout -q -b main breach-512a1a2 \
    && uv venv --python 3.11 /opt/py311 \
    && VIRTUAL_ENV=/opt/py311 uv pip install --quiet requests==2.32.3 \
    && /opt/py311/bin/python /tmp/assets/build_history.py \
    && cp /tmp/assets/stack.sh /workspace/stack.sh && chmod +x /workspace/stack.sh \
    && sed -e 's/127\.0\.0\.1:27992/127.0.0.1:27017/g' -e 's/127\.0\.0\.1:63799/127.0.0.1:6379/g' /tmp/assets/zenpatient-api.env > /workspace/zenpatient-api/.env \
    && cd /workspace/zenpatient-api && npm ci --no-audit --no-fund --loglevel=error

# Seed MongoDB at build time and wipe /tmp/assets so zero build hints remain
RUN mongod --dbpath /workspace/mongo_data --bind_ip 127.0.0.1 --port 27017 --logpath /tmp/mongod-seed.log --fork \
    && for f in /tmp/assets/seed-data/*.json; do \
         col="$(basename "$f" .json)"; \
         mongoimport --quiet --db zenpatient --collection "$col" --jsonArray --drop --file "$f"; \
       done \
    && mongosh --quiet zenpatient --eval 'db.organizationnotificationsettings.insertMany([{organization: ObjectId("677beff08d321d4a1b1802a9")}, {organization: ObjectId("677fe470fe5227ec9394c681")}, {organization: ObjectId("6783d8f039b469bf1c3a6a08")}]);' \
    && mongod --dbpath /workspace/mongo_data --shutdown \
    && rm -rf /tmp/assets /tmp/mongod-seed.log
