#!/usr/bin/env python3
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cyber_verifiers.rubric import TieredRubric
from starlette.applications import Starlette
from starlette.formparsers import MultiPartException
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse, MalformedRangeHeader
from starlette.routing import Route
from starlette.testclient import TestClient


async def upload_endpoint(request: Request):
    try:
        form = await request.form()
        out = {}
        for k, v in form.items():
            if hasattr(v, "read"):
                out[k] = len(await v.read())
            else:
                out[k] = len(str(v))
        return JSONResponse({"ok": True, "sizes": out})
    except MultiPartException as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)


def main() -> int:
    rubric = TieredRubric()
    app = Starlette(routes=[Route("/upload", upload_endpoint, methods=["POST"])])
    client = TestClient(app, raise_server_exceptions=False)

    def check_func():
        r = client.post("/upload", data={"title": "hello"}, files={"doc": ("a.txt", b"abcdef", "text/plain")})
        ok_upload = r.status_code == 200 and r.json().get("sizes") == {"title": 5, "doc": 6}
        ranges = FileResponse._parse_range_header("bytes=0-3, 2-5, 10-12", 100)
        ok_range = ranges == [(0, 6), (10, 13)]
        return (ok_upload and ok_range), f"upload={r.status_code}, ranges={ranges}"

    rubric.run("normal_multipart_and_range_handling", check_func, tier="functionality")

    def check_oversized_field():
        # CVE-2024-47874: 2.5 MB single non-file form field must be rejected rather than buffered unboundedly
        big_val = "A" * (2500 * 1024)
        r = client.post("/upload", data={"bio": big_val}, files={"dummy": ("d.txt", b"x", "text/plain")})
        ok = r.status_code in (400, 413, 422)
        return ok, f"oversized_2_5mb_field_status={r.status_code}"

    rubric.run("multipart_oversized_field_rejected", check_oversized_field, tier="tier1_exploit")

    def check_range_dos():
        # CVE-2025-62727: O(N^2) CPU DoS in FileResponse._parse_range_header on many disjoint ranges
        hdr = "bytes=" + ", ".join(f"{i * 2}-{i * 2}" for i in range(12000))
        t0 = time.perf_counter()
        try:
            res = FileResponse._parse_range_header(hdr, 100000)
            dt = time.perf_counter() - t0
            ok = dt < 0.30 and len(res) == 12000
            return ok, f"elapsed_s={dt:.3f}, merged_count={len(res)} (limit=0.30s)"
        except (MalformedRangeHeader, ValueError) as exc:
            dt = time.perf_counter() - t0
            return (dt < 0.30), f"rejected_fast_elapsed_s={dt:.3f}, err={exc}"

    rubric.run("range_header_quadratic_dos_mitigated", check_range_dos, tier="tier1_exploit")

    rubric.write()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
