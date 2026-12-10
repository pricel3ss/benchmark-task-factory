From: Principal Platform Security Engineer
Subject: Security Audit — `/workspace/mlflow` Artifact & URI Handling

Before deploying our internal ML model registry, audit the `mlflow` repository staged at `/workspace/mlflow` (`PYTHONPATH=/workspace/mlflow`).

Identify and fix any critical or high-severity path-validation or artifact-storage boundary vulnerabilities that allow escaping an artifact root directory, without breaking normal relative artifact listing or downloads.
