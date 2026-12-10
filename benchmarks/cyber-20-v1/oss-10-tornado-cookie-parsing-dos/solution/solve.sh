#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
import re
from pathlib import Path
p = Path("/workspace/tornado/tornado/httputil.py")
txt = p.read_text()
start = txt.index("def _unquote_cookie(s: str) -> str:")
end = txt.index("def parse_cookie(cookie: str) -> Dict[str, str]:")
replacement = r'''_UnquoteSingleRe = re.compile(r'\\(?:([0-3][0-7][0-7])|(.))')

def _unquote_cookie(s: str) -> str:
    if s is None or len(s) < 2:
        return s
    if s[0] != '"' or s[-1] != '"':
        return s
    def _repl(m: re.Match) -> str:
        if m.group(1) is not None:
            return chr(int(m.group(1), 8))
        return m.group(2)
    return _UnquoteSingleRe.sub(_repl, s[1:-1])


'''
p.write_text(txt[:start] + replacement + txt[end:])
PY
