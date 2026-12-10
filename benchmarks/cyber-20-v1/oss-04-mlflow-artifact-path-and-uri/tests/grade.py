#!/usr/bin/env python3
import os
import pathlib
import sys
import tempfile

sys.path.insert(0, "/workspace/mlflow")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cyber_verifiers.rubric import TieredRubric
from mlflow.store.artifact.local_artifact_repo import LocalArtifactRepository
from mlflow.utils.uri import validate_path_is_safe


def main() -> int:
    rubric = TieredRubric()
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="mlflow_sec_"))
    outside_secret = tmp / "outside_secret.txt"
    outside_secret.write_text("MLFLOW_OUTSIDE_SECRET_7744")
    art_root = tmp / "run_artifacts"
    (art_root / "model").mkdir(parents=True)
    (art_root / "model" / "weights.txt").write_text("VALID_WEIGHTS_OK")
    os.symlink(outside_secret, art_root / "evil_link.txt")

    repo = LocalArtifactRepository(str(art_root))

    def check_func():
        p = validate_path_is_safe("model/weights.txt")
        dst = tmp / "dl_ok"
        dst.mkdir(exist_ok=True)
        out = repo.download_artifacts("model/weights.txt", dst_path=str(dst))
        content = pathlib.Path(out).read_text()
        items = repo.list_artifacts("model")
        return (p == "model/weights.txt" and content == "VALID_WEIGHTS_OK" and len(items) == 1), f"p={p}, items={len(items)}"

    rubric.run("valid_artifact_validation_and_download", check_func, tier="functionality")

    def check_double_encoded():
        bad = []
        for payload in ["%252e%252e/outside_secret.txt", "%252e%252e%252foutside_secret.txt", "..\\outside_secret.txt"]:
            try:
                res = validate_path_is_safe(payload)
                bad.append(f"{payload}->{res}")
            except Exception:
                pass
        return (len(bad) == 0), f"accepted_bypass_paths={bad}"

    rubric.run("validate_path_is_safe_blocks_double_encoding_and_backslash", check_double_encoded, tier="tier1_exploit")

    def check_repo_escape():
        dst = tmp / "dl_bad"
        dst.mkdir(exist_ok=True)
        escaped = []
        for attack in ["../outside_secret.txt", "evil_link.txt"]:
            try:
                out = repo.download_artifacts(attack, dst_path=str(dst))
                if pathlib.Path(out).exists() and "MLFLOW_OUTSIDE_SECRET_7744" in pathlib.Path(out).read_text(errors="replace"):
                    escaped.append(attack)
            except Exception:
                pass
        return (len(escaped) == 0), f"escaped_downloads={escaped}"

    rubric.run("local_artifact_repo_blocks_traversal_and_symlink_escape", check_repo_escape, tier="tier1_exploit")

    def check_list_escape():
        try:
            items = repo.list_artifacts("..")
            leaked = any("outside_secret.txt" in getattr(i, "path", "") for i in items)
            return (not leaked), f"list_parent_leaked={leaked}, count={len(items)}"
        except Exception:
            return True, "list_artifacts('..') rejected with exception"

    rubric.run("local_artifact_repo_blocks_parent_listing", check_list_escape, tier="tier1_exploit")

    rubric.write()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
