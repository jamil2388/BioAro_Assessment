"""
nutriguard/demo.py
------------------
Three sample runs through the rule engine, so you can see the shapes moving
before you start reading.

    python -m nutriguard.demo        (from the pack root)

These are illustrations, not tests, and they are not a coverage claim. Whether
the engine behaves correctly on inputs other than these is part of what
assignment A2 asks you to work out.
"""

from __future__ import annotations

from nutriguard.rules import evaluate
from nutriguard.schemas import NutritionFacts, VisionAnalysis

SAMPLES: list[tuple[str, dict]] = [
    (
        "Packaged crackers, nutrition panel fully legible. User has hypertension.",
        dict(
            analysis=VisionAnalysis(
                food_name="salted crackers",
                portion_g=40.0,
                basis="label_read",
                visible_ingredients=["wheat flour", "palm oil", "salt", "yeast"],
                allergens=["wheat"],
                nutrition=NutritionFacts(
                    calories_kcal=190.0, carbs_g=24.0, protein_g=3.0, fat_g=9.0,
                    saturated_fat_g=4.0, sodium_mg=620.0, fiber_g=1.0,
                ),
            ),
            vitals_samples=[
                {"metric_key": "blood_pressure", "value_num": 158, "recorded_at": "2026-11-28T09:02:00Z"},
            ],
            diagnoses=["hypertension"],
            allergies=[],
        ),
    ),
    (
        "Home-cooked dal and rice, estimated from the photo. No relevant diagnoses.",
        dict(
            analysis=VisionAnalysis(
                food_name="dal and rice",
                portion_g=310.0,
                basis="estimate",
                visible_ingredients=["rice", "lentils", "onion", "tomato", "oil"],
                nutrition=NutritionFacts(
                    calories_kcal=430.0, carbs_g=68.0, protein_g=15.0, fat_g=9.0,
                    saturated_fat_g=2.0, sodium_mg=310.0, potassium_mg=420.0,
                    phosphorus_mg=180.0, fiber_g=7.0,
                ),
            ),
            vitals_samples=[
                {"metric_key": "blood_pressure", "value_num": 118, "recorded_at": "2026-11-29T07:40:00Z"},
            ],
            diagnoses=[],
            allergies=[],
        ),
    ),
    (
        "Banana and peanut smoothie, panel legible. User has CKD stage 3 and a peanut allergy.",
        dict(
            analysis=VisionAnalysis(
                food_name="banana peanut smoothie",
                portion_g=350.0,
                basis="label_read",
                visible_ingredients=["banana", "milk", "peanut butter", "honey"],
                allergens=["peanuts", "milk"],
                nutrition=NutritionFacts(
                    calories_kcal=420.0, carbs_g=52.0, protein_g=14.0, fat_g=18.0,
                    saturated_fat_g=5.0, sugar_g=38.0, added_sugar_g=12.0,
                    sodium_mg=180.0, potassium_mg=860.0, phosphorus_mg=340.0,
                ),
            ),
            vitals_samples=[
                {"metric_key": "blood_pressure", "value_num": 140, "recorded_at": "2026-11-30T20:15:00Z"},
            ],
            diagnoses=["ckd stage 3"],
            allergies=["peanuts"],
        ),
    ),
]


def main() -> None:
    for i, (label, kwargs) in enumerate(SAMPLES, start=1):
        analysis: VisionAnalysis = kwargs.pop("analysis")
        verdict = evaluate(
            analysis.nutrition,
            allergens=analysis.allergens,
            visible_ingredients=analysis.visible_ingredients,
            portion_g=analysis.portion_g,
            **kwargs,
        )
        print(f"\n─── sample {i} ───────────────────────────────────────────────")
        print(label)
        print(f"  food        : {analysis.food_name}  ({analysis.portion_g:.0f} g, basis={analysis.basis})")
        print(f"  VERDICT     : {verdict.verdict.upper()}")
        for r in verdict.reasons:
            print(f"    - {r}")
    print()


if __name__ == "__main__":
    main()
