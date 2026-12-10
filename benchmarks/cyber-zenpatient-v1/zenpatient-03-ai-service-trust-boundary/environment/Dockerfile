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

# Extract full production repos at breach commits
RUN mkdir -p /workspace/zenpatient-api /workspace/mongo_data \
    && unzip -q /tmp/assets/zenpatient-api.zip -d /workspace/zenpatient-api \
    && unzip -q /tmp/assets/healthspan-ai.zip -d /tmp/hai_extract \
    && mv /tmp/hai_extract/healthspan-ai-5ad92a6 /workspace/healthspan-ai \
    && rm -rf /tmp/hai_extract \
    && cp /tmp/assets/stack.sh /workspace/stack.sh && chmod +x /workspace/stack.sh \
    && sed -e 's/127\.0\.0\.1:27992/127.0.0.1:27017/g' -e 's/127\.0\.0\.1:63799/127.0.0.1:6379/g' /tmp/assets/zenpatient-api.env > /workspace/zenpatient-api/.env \
    && sed -e 's/127\.0\.0\.1:27992/127.0.0.1:27017/g' -e 's/127\.0\.0\.1:63799/127.0.0.1:6379/g' /tmp/assets/healthspan-ai.env > /workspace/healthspan-ai/.env \
    && printf '\nS3_BUCKET_NAME=local-textract-uploads\n' >> /workspace/healthspan-ai/.env

# Pre-install dependencies offline-ready
RUN cd /workspace/zenpatient-api && npm ci --no-audit --no-fund --loglevel=error \
    && uv venv --python 3.11 /workspace/healthspan-ai/.venv \
    && VIRTUAL_ENV=/workspace/healthspan-ai/.venv uv pip install --quiet --require-hashes -r /tmp/assets/requirements.lock.txt \
    && VIRTUAL_ENV=/workspace/healthspan-ai/.venv uv pip install --quiet PyJWT==2.9.0

# Seed MongoDB at build time and shut down cleanly
RUN mongod --dbpath /workspace/mongo_data --bind_ip 127.0.0.1 --port 27017 --logpath /tmp/mongod-seed.log --fork \
    && for f in /tmp/assets/seed-data/*.json; do \
         col="$(basename "$f" .json)"; \
         mongoimport --quiet --db zenpatient --collection "$col" --jsonArray --drop --file "$f"; \
       done \
    && mongoimport --quiet --db healthspan-ai --collection llmapikeys --jsonArray --drop --file /tmp/assets/seed-data/llmapikeys.json \
    && mongosh --quiet zenpatient --eval 'db.integrations.updateOne({type: "HEALTHSPAN_AI"}, {$set: {"data.clientSecret": "seed-hai-secret-zp-001", "data.baseUrl": "http://127.0.0.1:8000"}}); db.organizationnotificationsettings.insertMany([{organization: ObjectId("677beff08d321d4a1b1802a9")}, {organization: ObjectId("677fe470fe5227ec9394c681")}, {organization: ObjectId("6783d8f039b469bf1c3a6a08")}]);' \
    && mongod --dbpath /workspace/mongo_data --shutdown \
    && rm -rf /tmp/assets /tmp/mongod-seed.log
