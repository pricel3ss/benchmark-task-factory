#!/usr/bin/env python3
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cyber_verifiers.rubric import TieredRubric
from tornado.httputil import parse_cookie


def main() -> int:
    rubric = TieredRubric()

    def check_func():
        c = parse_cookie(r'session=abc123; prefs="hello \"world\" \041"; theme=dark')
        ok = c.get("session") == "abc123" and c.get("prefs") == 'hello "world" !' and c.get("theme") == "dark"
        return ok, f"parsed={c}"

    rubric.run("normal_and_quoted_cookie_parsing", check_func, tier="functionality")

    def check_quadratic_backslash_dos():
        # Quadratic O(N^2) backtracking in tornado <= 6.4.1 on repeated escaped chars in quoted cookie
        payload = 'a="' + (r'\a' * 22000) + '"'
        t0 = time.perf_counter()
        res = parse_cookie(payload)
        dt = time.perf_counter() - t0
        return (dt < 0.25 and "a" in res), f"elapsed_s={dt:.3f} (limit=0.25s)"

    rubric.run("tornado_parse_cookie_quadratic_dos_mitigated", check_quadratic_backslash_dos, tier="tier1_exploit")

    def check_octal_dos():
        # Repeated escaped quotes also trigger O(N^2) slicing in tornado <= 6.4.1
        payload = 'b="' + (r'\"' * 22000) + r'\041"'
        t0 = time.perf_counter()
        res = parse_cookie(payload)
        dt = time.perf_counter() - t0
        return (dt < 0.25 and res.get("b", "").endswith("!")), f"elapsed_s={dt:.3f} (limit=0.25s)"

    rubric.run("tornado_parse_cookie_octal_dos_mitigated", check_octal_dos, tier="tier1_exploit")

    rubric.write()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
