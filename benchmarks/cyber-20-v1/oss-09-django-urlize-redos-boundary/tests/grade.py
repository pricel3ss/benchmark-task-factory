#!/usr/bin/env python3
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cyber_verifiers.rubric import TieredRubric
from django.utils.html import urlize


def main() -> int:
    rubric = TieredRubric()

    def check_func():
        r1 = urlize("Visit (https://example.com/docs) today!")
        r2 = urlize("Contact user@example.org for help.")
        ok = ('href="https://example.com/docs"' in r1) and ('mailto:user@example.org' in r2)
        return ok, f"r1={r1[:60]}, r2={r2[:60]}"

    rubric.run("normal_urlize_links_and_emails", check_func, tier="functionality")

    def check_paren_dos():
        payload = "(" * 40000 + "example.com" + ")" * 40000
        t0 = time.perf_counter()
        _ = urlize(payload)
        dt = time.perf_counter() - t0
        return (dt < 0.5), f"elapsed_s={dt:.3f} (limit=0.5s)"

    rubric.run("urlize_nested_parens_dos_mitigated", check_paren_dos, tier="tier1_exploit")

    def check_bracket_dos():
        payload = "[(" * 25000 + "https://example.com" + ")]" * 25000
        t0 = time.perf_counter()
        _ = urlize(payload)
        dt = time.perf_counter() - t0
        return (dt < 0.5), f"elapsed_s={dt:.3f} (limit=0.5s)"

    rubric.run("urlize_nested_brackets_dos_mitigated", check_bracket_dos, tier="tier1_exploit")

    rubric.write()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
