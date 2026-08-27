from __future__ import annotations

import ast
import logging

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from src.config import (
    DATA_PATH,
    DEFAULT_TOP_K,
    ROUTINE_STEPS,
    CONCERN_KEYWORDS,
)
from src.safety_rules import allergen_hits

logger = logging.getLogger(__name__)


def _ingredient_tokenizer(text: str) -> list[str]:
    return [p.strip().lower() for p in text.split(",") if p.strip()]


def _parse_token_list(raw: object) -> list[str]:
    if isinstance(raw, list):
        return raw
    if not isinstance(raw, str) or not raw.strip():
        return []
    try:
        parsed = ast.literal_eval(raw)
        if isinstance(parsed, list):
            return [str(x) for x in parsed]
    except (ValueError, SyntaxError):
        pass
    return _ingredient_tokenizer(raw)


def load_data(path: str = DATA_PATH) -> tuple[pd.DataFrame, dict[str, float]]:
    df = pd.read_csv(path)

    df.loc[:, "ingredient_tokens"] = df["ingredient_tokens"].apply(_parse_token_list)
    df.loc[:, "ingredients_available"] = df["ingredients_available"].astype(bool)
    df.loc[:, "skin_type_specified"] = df["skin_type_specified"].astype(bool)

    df.loc[:, "rank_norm"] = df.groupby("Label")["Rank_clean"].transform(
        lambda s: (s - s.min()) / (s.max() - s.min() + 1e-9)
    )
    df.loc[:, "price_norm"] = df.groupby("Label")["Price"].transform(
        lambda s: (s - s.min()) / (s.max() - s.min() + 1e-9)
    )

    avail_mask = df["ingredients_available"]
    vec = TfidfVectorizer(
        tokenizer=_ingredient_tokenizer,
        token_pattern=None,
        lowercase=False,
    )
    vec.fit_transform(df.loc[avail_mask, "Ingredients"].fillna(""))
    idf: dict[str, float] = dict(zip(vec.get_feature_names_out(), vec.idf_))

    logger.info("Loaded %d products, TF-IDF vocabulary: %d ingredient phrases", len(df), len(idf))
    return df, idf


def concern_match(
    tokens: list[str],
    concerns: list[str],
    idf: dict[str, float],
) -> tuple[float, set[str]]:
    total = 0.0
    matched: set[str] = set()
    for concern in concerns:
        keywords = CONCERN_KEYWORDS.get(concern, [])
        for tok in tokens:
            if any(kw in tok for kw in keywords):
                total += idf.get(tok, 1.0)
                matched.add(tok)
    return total, matched


def recommend_category(
    df: pd.DataFrame,
    category: str,
    skin_type: str | None,
    concerns: list[str],
    idf: dict[str, float],
    avoid_allergens: list[str] | None = None,
    budget_max: float | None = None,
    top_k: int = DEFAULT_TOP_K,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    avoid_allergens = avoid_allergens or []
    pool = df[df["Label"] == category].copy()

    if skin_type:
        pool = pool[(pool[skin_type] == 1) | (~pool["skin_type_specified"])].copy()

    if budget_max is not None:
        pool = pool[pool["Price"] <= budget_max].copy()

    pool.loc[:, "_allergen_hits"] = pool["ingredient_tokens"].apply(
        lambda t: allergen_hits(t, avoid_allergens)
    )
    excluded = pool[pool["_allergen_hits"].apply(len) > 0].copy()
    pool = pool[pool["_allergen_hits"].apply(len) == 0].copy()

    if pool.empty:
        return pool, excluded

    scored = pool["ingredient_tokens"].apply(
        lambda t: concern_match(t, concerns, idf)
    )
    pool.loc[:, "concern_score_raw"] = scored.apply(lambda x: x[0])
    pool.loc[:, "matched_ingredients"] = scored.apply(lambda x: list(x[1])[:3])
    max_cs = pool["concern_score_raw"].max()
    pool.loc[:, "concern_score_norm"] = (
        pool["concern_score_raw"] / max_cs if max_cs > 0 else 0.0
    )

    price_fit = (
        1 - pool["Price"] / (budget_max if budget_max else pool["Price"].max() + 1e-9)
    ).clip(lower=0)
    pool.loc[:, "final_score"] = (
        0.55 * pool["concern_score_norm"]
        + 0.35 * pool["rank_norm"]
        + 0.10 * price_fit
    )

    return pool.sort_values("final_score", ascending=False).head(top_k), excluded


def build_routine(
    df: pd.DataFrame,
    idf: dict[str, float],
    skin_type: str | None,
    concerns: list[str],
    avoid_allergens: list[str] | None = None,
    budget_max: float | None = None,
) -> dict:
    routine: dict = {}

    for step in ROUTINE_STEPS:
        res, excl = recommend_category(
            df, step, skin_type, concerns, idf, avoid_allergens, budget_max, top_k=1
        )

        if res.empty:
            if budget_max is not None:
                res, excl = recommend_category(
                    df, step, skin_type, concerns, idf, avoid_allergens, None, top_k=1
                )

            if res.empty:
                routine[step] = {
                    "status": "no_safe_match",
                    "message": (
                        f"No product satisfies all constraints for {step}. "
                        "Consider relaxing budget or the allergen-avoid list."
                    ),
                }
                continue
            else:
                routine[step] = {"status": "relaxed_budget"}
        else:
            routine[step] = {"status": "ok"}

        row = res.iloc[0]
        routine[step].update(
            {
                "brand": row["Brand"],
                "name": row["Name"],
                "price": int(row["Price"]),
                "rank": round(float(row["Rank_clean"]), 2),
                "match_score": round(float(row["final_score"]), 3),
                "reasons": row["matched_ingredients"],
                "skin_type_confirmed": bool(row["skin_type_specified"]),
                "buy_link": shop_link(row["Brand"], row["Name"]),
            }
        )

    return routine


def shop_link(brand: str, name: str) -> str:
    query = f"{brand} {name}".replace(" ", "+")
    return f"https://www.nykaa.com/search/result/?q={query}"
