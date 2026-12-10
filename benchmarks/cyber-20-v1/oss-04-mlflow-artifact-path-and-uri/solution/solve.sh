#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
from pathlib import Path

# 1. Fix _decode iterative unquoting + backslash/drive/root checks in mlflow/utils/uri.py
uri_p = Path("/workspace/mlflow/mlflow/utils/uri.py")
txt = uri_p.read_text()
old = '''    # We must decode path before validating it
    path = _decode(path)'''
new = r'''    # Iteratively URL-decode to prevent double/multi-encoding traversal bypasses
    prev = None
    while prev != path:
        prev = path
        path = _decode(path)
    if "\\" in path or "\x00" in path:
        raise MlflowException("Invalid path", error_code=INVALID_PARAMETER_VALUE)'''
assert old in txt, "validate_path_is_safe target missing"
uri_p.write_text(txt.replace(old, new, 1))

# 2. Enforce canonical root containment in LocalArtifactRepository
repo_p = Path("/workspace/mlflow/mlflow/store/artifact/local_artifact_repo.py")
rtxt = repo_p.read_text()
old_dl = '''    def _download_file(self, remote_file_path, local_path):'''
new_dl = '''    def _assert_within_root(self, rel_path):
        import os
        root = os.path.realpath(self.artifact_dir)
        candidate = os.path.realpath(os.path.join(root, rel_path))
        if candidate != root and not candidate.startswith(root + os.sep):
            raise ValueError(f"Path escapes artifact root: {rel_path}")
        return candidate

    def _download_file(self, remote_file_path, local_path):
        self._assert_within_root(remote_file_path)'''
assert old_dl in rtxt, "_download_file target missing"
rtxt = rtxt.replace(old_dl, new_dl, 1)

old_list = '''    def list_artifacts(self, path=None):'''
new_list = '''    def list_artifacts(self, path=None):
        if path:
            self._assert_within_root(path)'''
assert old_list in rtxt, "list_artifacts target missing"
rtxt = rtxt.replace(old_list, new_list, 1)
repo_p.write_text(rtxt)
PY
