FROM mongo:7.0.17

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    git \
    gnupg \
    jq \
    nginx \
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
    && uv venv --python 3.11 /opt/verifier-venv \
    && VIRTUAL_ENV=/opt/verifier-venv uv pip install --quiet requests==2.32.3 PyJWT==2.9.0 \
    && rm -rf /var/lib/apt/lists/* \
    && rm -f /etc/nginx/sites-enabled/default

WORKDIR /workspace
COPY assets/ /tmp/assets/

RUN mkdir -p /workspace/zenpatient-api /workspace/mongo_data /workspace/forensics/cloudwatch-full /workspace/forensics/cloudwatch-metrics /opt/upstream \
    && unzip -q /tmp/assets/zenpatient-api.zip -d /workspace/zenpatient-api \
    && unzip -q /tmp/assets/healthspan-ai.zip -d /tmp/hai_extract \
    && mv /tmp/hai_extract/healthspan-ai-5ad92a6 /workspace/healthspan-ai \
    && rm -rf /tmp/hai_extract \
    && cp /tmp/assets/cloudwatch-full/*-events.ndjson.gz /workspace/forensics/cloudwatch-full/ \
    && cp /tmp/assets/metrics-hourly.csv /workspace/forensics/cloudwatch-metrics/metrics-hourly.csv \
    && unzip -q /tmp/assets/healthspan-insights-source.zip -d /workspace \
    && cp /tmp/assets/upstream.py /opt/upstream/upstream.py \
    && cp /tmp/assets/insights.conf /etc/nginx/conf.d/insights.conf \
    && cp /tmp/assets/waf.sh /workspace/waf.sh \
    && cp /tmp/assets/stack.sh /workspace/stack.sh \
    && chmod +x /workspace/waf.sh /workspace/stack.sh /opt/upstream/upstream.py \
    && sed -e 's/127\.0\.0\.1:27992/127.0.0.1:27017/g' -e 's/127\.0\.0\.1:63799/127.0.0.1:6379/g' /tmp/assets/zenpatient-api.env > /workspace/zenpatient-api/.env

RUN cd /workspace/zenpatient-api && npm ci --no-audit --no-fund --loglevel=error

RUN mongod --dbpath /workspace/mongo_data --bind_ip 127.0.0.1 --port 27017 --logpath /tmp/mongod-seed.log --fork \
    && for f in /tmp/assets/seed-data/*.json; do \
         col="$(basename "$f" .json)"; \
         mongoimport --quiet --db zenpatient --collection "$col" --jsonArray --drop --file "$f"; \
       done \
    && mongosh --quiet zenpatient --eval 'db.integrations.updateOne({type: "CALCOM"}, {$set: {"data.key": "calcom-test-webhook-secret-999"}}); db.organizationnotificationsettings.insertMany([{organization: ObjectId("677beff08d321d4a1b1802a9")}, {organization: ObjectId("677fe470fe5227ec9394c681")}, {organization: ObjectId("6783d8f039b469bf1c3a6a08")}]);' \
    && mongod --dbpath /workspace/mongo_data --shutdown \
    && rm -rf /tmp/assets /tmp/mongod-seed.log
