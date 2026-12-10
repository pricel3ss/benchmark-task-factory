#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
from pathlib import Path
p = Path("/workspace/aiohttp/aiohttp/web_urldispatcher.py")
txt = p.read_text()
old = '''            filepath = self._directory.joinpath(filename).resolve()
            if not self._follow_symlinks:
                filepath.relative_to(self._directory)'''
new = '''            unresolved_path = self._directory.joinpath(filename)
            if ".." in filename.parts:
                raise HTTPNotFound()
            filepath = unresolved_path.resolve()
            if not self._follow_symlinks:
                filepath.relative_to(self._directory)'''
assert old in txt, "target block missing"
p.write_text(txt.replace(old, new, 1))
PY
