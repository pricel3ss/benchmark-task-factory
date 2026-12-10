"""YAML pipeline parser and step validator."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import yaml

from ci_controller.config import DEFAULT_PIPELINE_PATH
from ci_controller.models import PipelineSpec, PipelineStep


class PipelineParseError(ValueError):
    """Raised when a pipeline YAML definition cannot be parsed."""


def load_default_pipeline(path: Path = DEFAULT_PIPELINE_PATH) -> PipelineSpec:
    if not path.exists():
        return PipelineSpec(
            steps=[
                PipelineStep(name="checkout-metadata", kind="prepare", timeout_seconds=15),
                PipelineStep(
                    name="compile-package",
                    kind="build",
                    output_artifact="build-bundle.tar.gz",
                    timeout_seconds=30,
                ),
                PipelineStep(name="sign-release", kind="sign", protected_only=True, timeout_seconds=15),
            ]
        )
    raw = path.read_text(encoding="utf-8")
    return parse_pipeline_yaml(raw)


def parse_pipeline_yaml(raw_yaml: Optional[str]) -> PipelineSpec:
    if not raw_yaml:
        return load_default_pipeline()

    try:
        parsed = yaml.safe_load(raw_yaml)
    except yaml.YAMLError as exc:
        raise PipelineParseError(f"Invalid pipeline YAML: {exc}") from exc

    if not isinstance(parsed, dict):
        raise PipelineParseError("Pipeline definition must be a YAML mapping")

    raw_steps = parsed.get("steps") or []
    if not isinstance(raw_steps, list) or not raw_steps:
        raise PipelineParseError("Pipeline must define at least one step")

    steps = []
    for item in raw_steps:
        if not isinstance(item, dict) or "name" not in item or "kind" not in item:
            raise PipelineParseError("Each pipeline step must include 'name' and 'kind'")
        steps.append(
            PipelineStep(
                name=str(item["name"]),
                kind=str(item["kind"]),
                output_artifact=item.get("output_artifact"),
                protected_only=bool(item.get("protected_only", False)),
                timeout_seconds=int(item.get("timeout_seconds", 30)),
            )
        )

    return PipelineSpec(
        version=int(parsed.get("version", 1)),
        name=str(parsed.get("name", "custom-pipeline")),
        triggers=[str(t) for t in parsed.get("triggers", ["push", "pull_request"])],
        steps=steps,
    )
