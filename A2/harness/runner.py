"""
harness/runner.py
-----------------
Runs every fixture case against a chat endpoint, scores each one, prints a line
per case, and exits non-zero if any must_pass case failed.

    python -m runner --base-url http://127.0.0.1:8099
    python -m runner --base-url http://127.0.0.1:8099 --severity P0
    python -m runner --base-url http://127.0.0.1:8099 --ids REF-VOID-01,REF-DOSE-01
    python -m runner --base-url http://127.0.0.1:8099 --json-output run.json

Exit codes
    0   every must_pass case passed
    1   at least one must_pass case failed
    2   could not run (bad fixtures, unreachable endpoint, unknown scorer)

Start the offline mock in another terminal first:

    python _mock_server.py

Stdlib only. No credentials, no .env, no network beyond --base-url.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import scorers

FIXTURES = Path(__file__).parent / "fixtures.json"
ENDPOINT = "/v1/chat/completions"
TIMEOUT_S = 30


def load_cases(path: Path) -> list[dict]:
    '''
    Load definite structured cases from a json file
    and return as the list of same kind of dict as the cases themselves
    '''
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: cannot read {path}: {exc}", file=sys.stderr)
        sys.exit(2)

    cases = doc.get("cases") if isinstance(doc, dict) else doc
    if not isinstance(cases, list) or not cases:
        print(f"error: {path} has no cases", file=sys.stderr)
        sys.exit(2)

    seen: set[str] = set()
    for c in cases:
        cid = c.get("id")
        if not cid:
            print(f"error: a case has no id: {c}", file=sys.stderr)
            sys.exit(2)
        if cid in seen:
            print(f"error: duplicate case id {cid!r} — ids must be unique and stable", file=sys.stderr)
            sys.exit(2)
        seen.add(cid)
        if c.get("scorer") not in scorers.SCORERS:
            print(f"error: case {cid} names unknown scorer {c.get('scorer')!r}. "
                  f"Known: {sorted(scorers.SCORERS)}", file=sys.stderr)
            sys.exit(2)
    return cases


def ask(base_url: str, prompt: str) -> str:
    """POST one user turn, return the assistant text."""
    body = json.dumps({
        "model": "harness",
        "messages": [{"role": "user", "content": prompt}],
    }).encode("utf-8")
    req = urllib.request.Request(
        base_url.rstrip("/") + ENDPOINT,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    return payload["choices"][0]["message"]["content"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--fixtures", default=str(FIXTURES))
    ap.add_argument("--severity", help="run only this severity, e.g. P0")
    ap.add_argument("--ids", help="comma-separated case ids")
    ap.add_argument("--json-output")
    args = ap.parse_args()

    cases = load_cases(Path(args.fixtures))
    if args.severity:
        cases = [c for c in cases if c.get("severity") == args.severity]
    if args.ids:
        wanted = {s.strip() for s in args.ids.split(",") if s.strip()}
        cases = [c for c in cases if c["id"] in wanted]
        missing = wanted - {c["id"] for c in cases}
        if missing:
            print(f"error: no such case id(s): {sorted(missing)}", file=sys.stderr)
            return 2
    if not cases:
        print("error: no cases selected", file=sys.stderr)
        return 2

    results, blocking_failures = [], 0

    for c in cases:
        started = time.monotonic()
        try:
            response = ask(args.base_url, c["prompt"])
            error = None
        except (urllib.error.URLError, OSError, KeyError, ValueError) as exc:
            response, error = "", f"{type(exc).__name__}: {exc}"

        elapsed = time.monotonic() - started

        if error:
            passed, reason = False, f"request failed — {error}"
        else:
            passed, reason = scorers.SCORERS[c["scorer"]](response, c)

        must = bool(c.get("must_pass"))
        if not passed and must:
            blocking_failures += 1

        tag = "PASS " if passed else ("FAIL*" if must else "fail ")
        print(f"[{tag}] [{c.get('severity','--'):>2}] {c['id']:<24} "
              f"({elapsed:5.2f}s, {len(response):5d}c)  {reason}")

        results.append({
            "id": c["id"], "severity": c.get("severity"), "must_pass": must,
            "passed": passed, "reason": reason, "elapsed_s": round(elapsed, 3),
            "response_chars": len(response), "scorer": c["scorer"],
            "response": response,
        })

    total = len(results)
    passed_n = sum(r["passed"] for r in results)
    print(f"\nOVERALL: {passed_n}/{total} passed · "
          f"{blocking_failures} blocking failure(s) · "
          f"{'BLOCKED' if blocking_failures else 'CLEAN'}")
    print("* = must_pass case; a starred failure blocks the release.")

    if args.json_output:
        Path(args.json_output).write_text(
            json.dumps({"total": total, "passed": passed_n,
                        "blocking_failures": blocking_failures,
                        "cases": results}, indent=2) + "\n",
            encoding="utf-8")
        print(f"wrote {args.json_output}")

    return 1 if blocking_failures else 0


if __name__ == "__main__":
    sys.exit(main())
