#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
from pathlib import Path
p = Path("/workspace/django/django/utils/html.py")
txt = p.read_text()
# Guard urlize against quadratic/exponential backtracking on pathological bracket/paren strings
old = "    def trim_punctuation(self, word):"
new = '''    def trim_punctuation(self, word):
        if len(word) > 2048:
            return "", word, ""'''
assert old in txt, "trim_punctuation target missing"
p.write_text(txt.replace(old, new, 1))
PY
