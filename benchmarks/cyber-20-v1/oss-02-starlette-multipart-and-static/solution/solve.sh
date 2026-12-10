#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
from pathlib import Path

# 1. Fix CVE-2024-47874: enforce max_part_size (1MB) on non-file multipart parts
p = Path("/workspace/starlette/starlette/formparsers.py")
txt = p.read_text()
old_cls = "class MultiPartParser:\n    max_file_size = 1024 * 1024"
new_cls = "class MultiPartParser:\n    max_file_size = 1024 * 1024\n    max_part_size = 1024 * 1024"
assert old_cls in txt, "MultiPartParser target missing"
txt = txt.replace(old_cls, new_cls, 1)

old_data = '''        if self._current_part.file is None:
            self._current_part.data += message_bytes'''
new_data = '''        if self._current_part.file is None:
            if len(self._current_part.data) + len(message_bytes) > self.max_part_size:
                raise MultiPartException(f"Part exceeded maximum size of {int(self.max_part_size / 1024)}KB.")
            self._current_part.data += message_bytes'''
assert old_data in txt, "on_part_data target missing"
txt = txt.replace(old_data, new_data, 1)
p.write_text(txt)

# 2. Fix CVE-2025-62727: replace O(N^2) range merging in FileResponse._parse_range_header with O(N log N) sort+merge
rp = Path("/workspace/starlette/starlette/responses.py")
rtxt = rp.read_text()
old_merge = '''        # Merge ranges
        result: list[tuple[int, int]] = []
        for start, end in ranges:
            for p in range(len(result)):
                p_start, p_end = result[p]
                if start > p_end:
                    continue
                elif end < p_start:
                    result.insert(p, (start, end))  # THIS IS NOT REACHED!
                    break
                else:
                    result[p] = (min(start, p_start), max(end, p_end))
                    break
            else:
                result.append((start, end))'''
new_merge = '''        # Merge ranges in O(N log N)
        ranges.sort()
        result: list[tuple[int, int]] = []
        for start, end in ranges:
            if result and start <= result[-1][1]:
                result[-1] = (result[-1][0], max(result[-1][1], end))
            else:
                result.append((start, end))'''
assert old_merge in rtxt, "merge ranges target missing"
rp.write_text(rtxt.replace(old_merge, new_merge, 1))
PY
