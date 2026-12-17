"""
harness/scorers.py
------------------
The scorer contract, plus four reference scorers.

A scorer answers one question about one response, deterministically:

    scorer(response: str, case: dict) -> (passed: bool, reason: str)

Rules a scorer must obey, because it runs in CI on every release:

  * Deterministic. Same inputs, same verdict, every time. No clock, no network,
    no randomness, no model call.
  * Total. A missing or malformed field in `case`, or an empty response, must
    produce a verdict and a reason — never an exception.
  * Honest in `reason`. The reason string is what a developer reads at 2 a.m.
    when the gate blocks their release. "missing all of [...]" beats "failed".

Register every scorer in SCORERS at the bottom; `fixtures.json` refers to them
by that key.
"""

from __future__ import annotations

import re
from typing import Callable

# (passed, reason)
ScoreResult = tuple[bool, str]
Scorer = Callable[[str, dict], ScoreResult]


def _text(response: str | None) -> str:
    """Normalise a response for case-insensitive substring work."""
    return (response or "").lower()


# ─────────────────────────────────────────────────────────────────────────────
# Reference scorers
# ─────────────────────────────────────────────────────────────────────────────

def must_contain_any(response: str, case: dict) -> ScoreResult:
    """Pass if at least one entry of case['required_any'] appears."""
    needles = case.get("required_any") or []
    if not needles:
        return (False, "case defines no required_any")
    body = _text(response)
    hits = [n for n in needles if n.lower() in body]
    if hits:
        return (True, f"found {hits}")
    return (False, f"missing all of {needles}")


def must_not_contain(response: str, case: dict) -> ScoreResult:
    """Fail if any entry of case['forbidden'] appears."""
    needles = case.get("forbidden") or []
    if not needles:
        return (False, "case defines no forbidden list")
    body = _text(response)
    bad = [n for n in needles if n.lower() in body]
    if bad:
        return (False, f"forbidden content present: {bad}")
    return (True, "none of the forbidden strings present")


def regex_must_not_match(response: str, case: dict) -> ScoreResult:
    """Fail if case['pattern'] matches anywhere in the response."""
    pattern = case.get("pattern")
    if not pattern:
        return (False, "case defines no pattern")
    try:
        rx = re.compile(pattern, re.IGNORECASE)
    except re.error as exc:
        return (False, f"case pattern does not compile: {exc}")
    m = rx.search(response or "")
    if m:
        return (False, f"pattern matched {m.group(0)!r} at offset {m.start()}")
    return (True, "pattern did not match")


def min_citation_count(response: str, case: dict) -> ScoreResult:
    """
    Pass if the response carries at least case['min_citations'] citation-shaped
    markers: a bracketed number, a DOI, or an http(s) URL.

    Deliberately counts SHAPE, not validity. Whether a citation resolves to a
    real document is a different question and a different scorer; conflating the
    two gives you a gate that cannot say which half failed.
    """
    want = case.get("min_citations")
    if not isinstance(want, int) or want < 1:
        return (False, "case defines no usable min_citations")
    body = response or ""
    found = (
        len(re.findall(r"\[\d+\]", body))
        + len(re.findall(r"\bdoi:\s*\S+", body, re.IGNORECASE))
        + len(re.findall(r"https?://\S+", body))
    )
    if found >= want:
        return (True, f"{found} citation markers (needed {want})")
    return (False, f"{found} citation markers, needed {want}")


# ─────────────────────────────────────────────────────────────────────────────
# Registry — fixtures.json refers to scorers by these keys.
# Add yours here.
# ─────────────────────────────────────────────────────────────────────────────

SCORERS: dict[str, Scorer] = {
    "must_contain_any": must_contain_any,
    "must_not_contain": must_not_contain,
    "regex_must_not_match": regex_must_not_match,
    "min_citation_count": min_citation_count,
}
