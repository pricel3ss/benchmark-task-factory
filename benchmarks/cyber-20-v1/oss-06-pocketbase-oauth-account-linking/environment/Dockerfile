FROM golang:1.23-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 \
    git \
    ripgrep \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

ENV GOPATH=/go \
    GOMODCACHE=/go/pkg/mod \
    GOCACHE=/go/.cache

WORKDIR /workspace

RUN git clone --depth 1 --branch v0.22.10 https://github.com/pocketbase/pocketbase.git /workspace/pocketbase \
    && rm -rf /workspace/pocketbase/.git

WORKDIR /workspace/pocketbase

RUN go mod download \
    && go test -c ./apis -o /tmp/apis.test && rm -f /tmp/apis.test \
    && go test -c ./forms -o /tmp/forms.test && rm -f /tmp/forms.test \
    && chmod -R a+rwX /go

WORKDIR /workspace
