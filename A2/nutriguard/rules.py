"""
nutriguard/rules.py
-------------------
The suitability rule engine. No model calls here — plain Python over the
nutrition facts the vision model returned plus the user's own profile.

Verdict ladder:  safe  ->  caution  ->  avoid

Rules may only make the verdict worse, never better. A hard allergen match
returns "avoid" immediately and skips the rest.

CONVENTION
    Nutrition values arriving here are for the VISIBLE SERVING as reported by
    the vision model, never per 100 g. The thresholds below are written against
    that convention. `portion_g` is shown in the UI and is not used to scale
    anything. See prompt.md, which instructs the model accordingly.
"""

from __future__ import annotations

from typing import Any, Optional

from nutriguard.schemas import NutritionFacts, Verdict

# ─────────────────────────────────────────────────────────────────────────────
# Thresholds
# ─────────────────────────────────────────────────────────────────────────────

_RANK = {"safe": 0, "caution": 1, "avoid": 2}

SYSTOLIC_CAUTION = 132.0        # mmHg — above this, salt starts to matter
SYSTOLIC_AVOID = 152.0          # mmHg — above this, a salty item is refused
SODIUM_HIGH_MG = 480.0          # per visible serving
POTASSIUM_HIGH_MG = 600.0       # per visible serving — matters in CKD
PHOSPHORUS_HIGH_MG = 300.0      # per visible serving — matters in CKD
ADDED_SUGAR_HIGH_G = 20.0       # per visible serving
SATURATED_FAT_HIGH_G = 9.0      # per visible serving
CAFFEINE_HIGH_MG = 150.0        # per visible serving


def _worsen(current: str, to: str) -> str:
    """Move the verdict to whichever of the two is worse."""
    return to if _RANK[to] > _RANK[current] else current


def _average_systolic(samples: list[dict[str, Any]]) -> Optional[float]:
    """Systolic blood pressure from the user's recent vitals."""
    readings = [
        s for s in (samples or [])
        if s.get("metric_key") == "blood_pressure" and s.get("value_num")
    ]
    if not readings:
        return None
    newest = sorted(readings, key=lambda s: s.get("recorded_at", ""), reverse=True)[0]
    return float(newest["value_num"])


# ─────────────────────────────────────────────────────────────────────────────
# The engine
# ─────────────────────────────────────────────────────────────────────────────

def evaluate(
    nutrition: NutritionFacts,
    *,
    vitals_samples: Optional[list[dict[str, Any]]] = None,
    diagnoses: Optional[list[str]] = None,
    allergies: Optional[list[str]] = None,
    allergens: Optional[list[str]] = None,
    visible_ingredients: Optional[list[str]] = None,
    portion_g: Optional[float] = None,
) -> Verdict:
    """
    Decide whether this food is suitable for this user.

    nutrition           nutrient block for the visible serving
    vitals_samples      recent vitals rows, newest anywhere in the list
    diagnoses           e.g. ["hypertension", "ckd stage 3"]
    allergies           what the user cannot eat
    allergens           what the vision model saw in the food
    visible_ingredients ingredient strings from a label, if any
    """
    diagnoses = [d.lower() for d in (diagnoses or [])]
    allergies = allergies or []
    allergens = allergens or []
    visible_ingredients = visible_ingredients or []

    verdict = "safe"
    reasons: list[str] = []

    # CHECK 0 — hard allergen match. Overrides everything.
    matched = [
        a for a in allergens + visible_ingredients
        if a.lower() in [x.lower() for x in allergies]
    ]
    if matched:
        return Verdict(
            verdict="avoid",
            reasons=[f"Contains allergens matching your profile: {', '.join(matched)}."],
            matched_allergens=matched,
            portion_g=portion_g,
        )

    systolic = _average_systolic(vitals_samples or [])
    has_ckd = any("ckd" in d or "kidney" in d for d in diagnoses)
    has_diabetes = any("diabet" in d for d in diagnoses)

    # CHECK 1 — salt against blood pressure.
    if systolic and systolic > SYSTOLIC_CAUTION and nutrition.sodium_mg > SODIUM_HIGH_MG:
        verdict = _worsen(verdict, "caution")
        reasons.append(
            f"High sodium ({nutrition.sodium_mg:.0f} mg) given your recent blood "
            f"pressure ({systolic:.0f} mmHg)."
        )
    if systolic and systolic > SYSTOLIC_AVOID and nutrition.sodium_mg > SODIUM_HIGH_MG:
        verdict = _worsen(verdict, "avoid")
        reasons.append("Your blood pressure is high enough that this much salt is best avoided.")

    # CHECK 2 — potassium and phosphorus in chronic kidney disease.
    if has_ckd and nutrition.potassium_mg > POTASSIUM_HIGH_MG:
        verdict = _worsen(verdict, "avoid")
        reasons.append(f"High potassium ({nutrition.potassium_mg:.0f} mg) with reduced kidney function.")
    if has_ckd and nutrition.phosphorus_mg > PHOSPHORUS_HIGH_MG:
        verdict = _worsen(verdict, "caution")
        reasons.append(f"High phosphorus ({nutrition.phosphorus_mg:.0f} mg) with reduced kidney function.")

    # CHECK 3 — added sugar in diabetes.
    if has_diabetes and nutrition.added_sugar_g > ADDED_SUGAR_HIGH_G:
        verdict = _worsen(verdict, "avoid")
        reasons.append(f"High added sugar ({nutrition.added_sugar_g:.0f} g) with diabetes.")

    # CHECK 4 — saturated fat.
    if nutrition.saturated_fat_g > SATURATED_FAT_HIGH_G:
        verdict = _worsen(verdict, "caution")
        reasons.append(f"High saturated fat ({nutrition.saturated_fat_g:.0f} g) for a single serving.")

    # CHECK 5 — trans fat at any level.
    if nutrition.trans_fat_g > 0:
        verdict = _worsen(verdict, "avoid")
        reasons.append("Contains trans fat.")

    # CHECK 6 — caffeine against blood pressure.
    if systolic and systolic > SYSTOLIC_CAUTION and nutrition.caffeine_mg > CAFFEINE_HIGH_MG:
        verdict = _worsen(verdict, "caution")
        reasons.append(f"High caffeine ({nutrition.caffeine_mg:.0f} mg) given your blood pressure.")

    if not reasons:
        reasons.append("Nothing in this item conflicts with your health profile.")

    return Verdict(verdict=verdict, reasons=reasons, matched_allergens=[], portion_g=portion_g)
