FROM python:3.11-slim
ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONPATH=/workspace/mlflow
RUN apt-get update && apt-get install -y --no-install-recommends git curl ripgrep procps \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /workspace
RUN git clone --depth 1 --branch v2.9.2 https://github.com/mlflow/mlflow.git /workspace/mlflow \
    && rm -rf /workspace/mlflow/.git \
    && pip install --no-cache-dir -r /workspace/mlflow/requirements/skinny-requirements.txt "protobuf<5" flask sqlalchemy pytest \
    && python3 -c "from mlflow.store.artifact.local_artifact_repo import LocalArtifactRepository; from mlflow.utils.uri import validate_path_is_safe; print('mlflow import ok')"
