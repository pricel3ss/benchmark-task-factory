#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
from pathlib import Path

p = Path("/workspace/werkzeug/src/werkzeug/debug/__init__.py")
txt = p.read_text()

# Ensure host_is_trusted & SecurityError are imported
if "from ..sansio.utils import host_is_trusted" not in txt:
    txt = txt.replace(
        "from ..exceptions import NotFound",
        "from ..exceptions import NotFound\nfrom ..exceptions import SecurityError\nfrom ..sansio.utils import host_is_trusted",
        1,
    )

# Add trusted_hosts attribute to DebuggedApplication.__init__
old_init = "        self.console_path = console_path"
new_init = "        self.console_path = console_path\n        self.trusted_hosts: list[str] = ['.localhost', '127.0.0.1']"
assert old_init in txt
txt = txt.replace(old_init, new_init, 1)

# Enforce trusted_hosts check on all debugger/console requests in __call__
old_call = '''        request = Request(environ)
        response = self.debug_application
        if request.args.get("__debugger__") == "yes":'''
new_call = '''        request = Request(environ)
        response = self.debug_application
        if request.args.get("__debugger__") == "yes" or (
            self.evalex and self.console_path is not None and request.path == self.console_path
        ):
            if not host_is_trusted(request.host, self.trusted_hosts):
                return SecurityError()(environ, start_response)
        if request.args.get("__debugger__") == "yes":'''
assert old_call in txt
txt = txt.replace(old_call, new_call, 1)

p.write_text(txt)
print("Patched Werkzeug DebuggedApplication trusted_hosts check cleanly.")
PY
