"""
nutriguard/schemas.py
---------------------
Data shapes for the NutriGuard food-suitability feature.

Three layers:

  1. VisionAnalysis   — what the vision model returns after looking at a photo
  2. NutritionFacts   — the nutrient block inside that analysis
  3. Verdict          — what the rule engine produces and the app shows

The vision model is asked to return JSON matching VisionAnalysis. See
nutriguard/prompt.md for the exact instructions it is given.
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class NutritionFacts(BaseModel):
    """
    Nutrient content of the serving the vision model reports.

    Values are for the VISIBLE SERVING, not per 100 g. See prompt.md.
    """

    # Macros
    calories_kcal: float = 0.0
    carbs_g: float = 0.0
    protein_g: float = 0.0
    fat_g: float = 0.0
    saturated_fat_g: float = 0.0
    trans_fat_g: float = 0.0
    sugar_g: float = 0.0
    added_sugar_g: float = 0.0
    fiber_g: float = 0.0

    # Electrolytes and minerals
    sodium_mg: float = 0.0
    potassium_mg: float = 0.0
    phosphorus_mg: float = 0.0
    calcium_mg: float = 0.0
    iron_mg: float = 0.0

    # Other
    cholesterol_mg: float = 0.0
    caffeine_mg: float = 0.0


class VisionAnalysis(BaseModel):
    """The vision model's reading of one photo."""

    food_name: str = "unknown"
    portion_g: float = 0.0
    contents_not_visible: bool = False
    nutrition: NutritionFacts = Field(default_factory=NutritionFacts)
    allergens: list[str] = Field(default_factory=list)
    visible_ingredients: list[str] = Field(default_factory=list)
    # "label_read" | "label_partial" | "estimate"
    basis: str = "estimate"


class Verdict(BaseModel):
    """What the rule engine decides."""

    # "safe" | "caution" | "avoid"
    verdict: str = "safe"
    reasons: list[str] = Field(default_factory=list)
    matched_allergens: list[str] = Field(default_factory=list)
    portion_g: Optional[float] = None
