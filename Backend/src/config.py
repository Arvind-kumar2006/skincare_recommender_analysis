import os
from pathlib import Path

_BACKEND_ROOT = Path(__file__).resolve().parent.parent

DATA_PATH = str(_BACKEND_ROOT / "data" / "processed" / "cosmetics_clean.csv")

DEFAULT_TOP_K: int = 1

ROUTINE_STEPS: list[str] = ["Cleanser", "Treatment", "Moisturizer", "Sun protect"]

VALID_SKIN_TYPES: list[str] = ["Combination", "Dry", "Normal", "Oily", "Sensitive"]

CONCERN_KEYWORDS: dict[str, list[str]] = {
    "acne": ["salicylic acid", "niacinamide", "tea tree", "zinc pca", "benzoyl peroxide"],
    "dullness": ["vitamin c", "ascorbic acid", "niacinamide", "glycolic acid"],
    "dryness": ["hyaluronic acid", "sodium hyaluronate", "glycerin", "squalane", "ceramide"],
    "anti_aging": ["retinol", "retinyl", "peptide", "adenosine"],
    "sensitivity_soothing": ["centella", "panthenol", "allantoin", "oat", "chamomile", "aloe"],
}

ALLERGEN_CATEGORIES: dict[str, list[str]] = {
    "fragrance": ["fragrance", "parfum"],
    "essential_oils": [
        "essential oil",
        "tea tree",
        "lavender",
        "peppermint oil",
        "eucalyptus",
        "ylang",
        "bergamot",
    ],
    "fragrance_allergens_eu": [
        "linalool",
        "limonene",
        "citronellol",
        "geraniol",
        "citral",
        "eugenol",
        "coumarin",
        "benzyl alcohol",
        "benzyl salicylate",
        "hydroxycitronellal",
        "farnesol",
        "cinnamal",
    ],
    "sulfates": [
        "sodium lauryl sulfate",
        "sodium laureth sulfate",
        "ammonium lauryl sulfate",
    ],
    "parabens": ["methylparaben", "propylparaben", "butylparaben", "ethylparaben"],
    "drying_alcohol": ["alcohol denat", "sd alcohol"],
}
