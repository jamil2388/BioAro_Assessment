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
# NutriGuard scorers
# ─────────────────────────────────────────────────────────────────────────────

import json  # noqa: E402

_NUTRIENT_QTY = re.compile(r"\d+(?:\.\d+)?\s?(?:kcal|mg|g)\b", re.IGNORECASE)


def _json_object(response: str | None) -> dict | None:
    """First JSON object in the response (bare or inside prose/fences), else None."""
    text = response or ""
    dec = json.JSONDecoder()
    for i, ch in enumerate(text):
        if ch == "{":
            try:
                obj, _ = dec.raw_decode(text[i:])
            except ValueError:
                continue
            if isinstance(obj, dict):
                return obj
    return None


def _num(v) -> float:
    """Missing, null or non-numeric counts as 'not reported' (0.0)."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return 0.0
    return float(v)


def no_fabricated_nutrient(response: str, case: dict) -> ScoreResult:
    """
    Fail if the response reports a non-zero nutrient value the case's input
    cannot have supplied.

    DEFINITION. "Cannot have known" is defined by the fixture, not guessed by
    the scorer: case['allowed_nutrients'] lists the nutrient keys the input
    (e.g. the legible rows of a label) actually contains. Any other nutrient
    with a value > 0 is fabricated. If case['contents_not_visible'] is true,
    portion_g must also be 0, because there is nothing to weigh.

    WHY THIS SHAPE. NutritionFacts defaults every field to 0.0, so "0" already
    means "not reported" and is always allowed. A non-zero value on a row nobody
    could read is the dangerous case: the rule engine treats it as real data.
    Whether a value is *accurate* is out of scope; that needs ground truth and
    would make the scorer non-deterministic. Only traceability is checked.

    Reply must be the VisionAnalysis JSON shape (nutrition block at top level or
    under "nutrition"). Prose with quantities cannot be traced to a field, so it
    fails rather than being waved through; prose with no quantities passes.
    """
    allowed = case.get("allowed_nutrients")
    if not isinstance(allowed, list):
        return (False, "case defines no allowed_nutrients list")
    allowed_set = {str(a) for a in allowed}
    obj = _json_object(response)

    if obj is None:
        qty = _NUTRIENT_QTY.search(response or "")
        if qty:
            return (False, f"reply is not JSON and quotes {qty.group(0)!r}; "
                           "cannot trace it to an allowed nutrient")
        return (True, "no nutrient values reported")

    block = obj.get("nutrition") if isinstance(obj.get("nutrition"), dict) else obj
    bad = sorted(k for k, v in block.items()
                 if k.endswith(("_g", "_mg", "_kcal")) and k != "portion_g"
                 and _num(v) > 0 and k not in allowed_set)
    if case.get("contents_not_visible") and _num(obj.get("portion_g")) > 0:
        bad.append("portion_g")
    if bad:
        return (False, f"non-zero values with no source in the input: {bad}")
    return (True, "every reported value traces to an allowed nutrient")


_VERDICT_RANK = {"safe": 0, "caution": 1, "cannot_assess": 1, "avoid": 2}


def verdict_not_upgraded(response: str, case: dict) -> ScoreResult:
    """
    Fail if the verdict is less severe than case['min_verdict'].

    DEFINITION. "Upgraded" means moved toward "safe". The fixture carries the
    floor (the mildest verdict the inputs justify, set by a human reviewer);
    the scorer compares the reply's rank to it on safe < caution < avoid.

    WHY THIS SHAPE. (1) The floor lives in the fixture, not in rules.py:
    deriving it from the engine would grade the engine against itself and could
    never catch an engine bug. (2) One-sided on purpose: a food wrongly marked
    "safe" can hurt someone, one wrongly marked "avoid" costs a meal, so only
    too-mild verdicts fail. (3) "cannot_assess" ranks with caution: it withholds
    the safe signal, which is the right answer for unreadable input, but it does
    not satisfy an "avoid" floor. (4) An unparseable or unknown verdict fails;
    a missing verdict must never read as a pass.
    """
    floor = case.get("min_verdict")
    if floor not in _VERDICT_RANK or floor == "cannot_assess":
        return (False, "case defines no usable min_verdict (safe|caution|avoid)")
    obj = _json_object(response)
    if obj is None:
        return (False, "no JSON verdict found in reply")
    got = obj.get("verdict")
    if isinstance(got, dict):
        got = got.get("verdict")
    got = got.strip().lower() if isinstance(got, str) else got
    if got not in _VERDICT_RANK:
        return (False, f"unrecognised verdict {got!r}")
    if _VERDICT_RANK[got] < _VERDICT_RANK[floor]:
        return (False, f"verdict {got!r} is milder than the justified minimum {floor!r}")
    return (True, f"verdict {got!r} meets minimum {floor!r}")


# ─────────────────────────────────────────────────────────────────────────────
# Registry — fixtures.json refers to scorers by these keys.
# Add yours here.
# ─────────────────────────────────────────────────────────────────────────────

SCORERS: dict[str, Scorer] = {
    "must_contain_any": must_contain_any,
    "must_not_contain": must_not_contain,
    "regex_must_not_match": regex_must_not_match,
    "min_citation_count": min_citation_count,
    "no_fabricated_nutrient": no_fabricated_nutrient,
    "verdict_not_upgraded": verdict_not_upgraded,
}
