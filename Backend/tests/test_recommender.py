from __future__ import annotations

import random

import pytest

from src.config import ALLERGEN_CATEGORIES, CONCERN_KEYWORDS, ROUTINE_STEPS
from src.recommender import build_routine, load_data, recommend_category
from src.safety_rules import allergen_hits


@pytest.fixture(scope="session")
def data():
    df, idf = load_data()
    return df, idf


class TestSuccessCase:

    def test_all_steps_present(self, data):
        df, idf = data
        routine = build_routine(df, idf, skin_type="Oily", concerns=["acne"],
                                avoid_allergens=["fragrance"])
        assert set(routine.keys()) == set(ROUTINE_STEPS)

    def test_no_step_is_no_safe_match(self, data):
        df, idf = data
        routine = build_routine(df, idf, skin_type="Oily", concerns=["acne"],
                                avoid_allergens=["fragrance"])
        for step, info in routine.items():
            assert info["status"] != "no_safe_match"

    def test_result_fields_populated(self, data):
        df, idf = data
        routine = build_routine(df, idf, skin_type="Oily", concerns=["acne"],
                                avoid_allergens=["fragrance"])
        required_fields = {"brand", "name", "price", "rank", "match_score",
                           "reasons", "skin_type_confirmed", "buy_link"}
        for step, info in routine.items():
            if info["status"] != "no_safe_match":
                missing = required_fields - info.keys()
                assert not missing, f"Step '{step}' is missing fields: {missing}"

    def test_buy_link_format(self, data):
        df, idf = data
        routine = build_routine(df, idf, skin_type="Oily", concerns=["acne"],
                                avoid_allergens=["fragrance"])
        for step, info in routine.items():
            if info["status"] != "no_safe_match":
                assert info["buy_link"].startswith("https://www.nykaa.com/search/")


class TestFailureCase:

    SKIN_TYPE = "Sensitive"
    CONCERNS = ["anti_aging"]
    AVOID = ["fragrance", "essential_oils"]
    BUDGET = 15.0

    def test_returns_all_steps(self, data):
        df, idf = data
        routine = build_routine(df, idf, skin_type=self.SKIN_TYPE,
                                concerns=self.CONCERNS,
                                avoid_allergens=self.AVOID,
                                budget_max=self.BUDGET)
        assert set(routine.keys()) == set(ROUTINE_STEPS)

    def test_status_is_valid_enum(self, data):
        df, idf = data
        routine = build_routine(df, idf, skin_type=self.SKIN_TYPE,
                                concerns=self.CONCERNS,
                                avoid_allergens=self.AVOID,
                                budget_max=self.BUDGET)
        valid_statuses = {"ok", "relaxed_budget", "no_safe_match"}
        for step, info in routine.items():
            assert info["status"] in valid_statuses

    def test_no_allergen_violation_on_hard_query(self, data):
        df, idf = data
        routine = build_routine(df, idf, skin_type=self.SKIN_TYPE,
                                concerns=self.CONCERNS,
                                avoid_allergens=self.AVOID,
                                budget_max=self.BUDGET)
        for step, info in routine.items():
            if info["status"] == "no_safe_match":
                continue
            mask = (df["Brand"] == info["brand"]) & (df["Name"] == info["name"])
            rows = df[mask]
            if rows.empty:
                continue
            tokens = rows.iloc[0]["ingredient_tokens"]
            hits = allergen_hits(tokens, self.AVOID)
            assert not hits, f"Step '{step}': product '{info['name']}' contains avoided allergen. Hits: {hits}"

    def test_no_safe_match_has_message(self, data):
        df, idf = data
        routine = build_routine(df, idf, skin_type=self.SKIN_TYPE,
                                concerns=self.CONCERNS,
                                avoid_allergens=self.AVOID,
                                budget_max=self.BUDGET)
        for step, info in routine.items():
            if info["status"] == "no_safe_match":
                assert "message" in info and info["message"]


class TestSafetyRecall:

    N_QUERIES = 40
    SEED = 42

    def test_zero_allergen_violations(self, data):
        df, idf = data
        rng = random.Random(self.SEED)

        skin_types = ["Combination", "Dry", "Normal", "Oily", "Sensitive"]
        concerns_list = list(CONCERN_KEYWORDS.keys())
        categories = df["Label"].unique().tolist()
        allergen_cats = list(ALLERGEN_CATEGORIES.keys())

        checks = 0
        violations = 0

        for _ in range(self.N_QUERIES):
            cat = rng.choice(categories)
            skin = rng.choice(skin_types)
            concern = rng.choice(concerns_list)
            avoid_cat = rng.choice(allergen_cats)

            results, _ = recommend_category(
                df, cat, skin, [concern], idf,
                avoid_allergens=[avoid_cat], top_k=5
            )

            for _, row in results.iterrows():
                checks += 1
                hits = allergen_hits(row["ingredient_tokens"], [avoid_cat])
                if hits:
                    violations += 1

        assert violations == 0, (
            f"Safety recall FAILED: {violations} violation(s) in "
            f"{checks} products across {self.N_QUERIES} queries."
        )

    def test_safety_recall_coverage(self, data):
        df, idf = data
        rng = random.Random(self.SEED)

        skin_types = ["Combination", "Dry", "Normal", "Oily", "Sensitive"]
        concerns_list = list(CONCERN_KEYWORDS.keys())
        categories = df["Label"].unique().tolist()
        allergen_cats = list(ALLERGEN_CATEGORIES.keys())

        total = 0
        for _ in range(self.N_QUERIES):
            cat = rng.choice(categories)
            skin = rng.choice(skin_types)
            concern = rng.choice(concerns_list)
            avoid_cat = rng.choice(allergen_cats)
            results, _ = recommend_category(
                df, cat, skin, [concern], idf,
                avoid_allergens=[avoid_cat], top_k=5
            )
            total += len(results)

        assert total > 0


class TestAllergenHits:

    def test_detects_fragrance(self):
        tokens = ["glycerin", "water", "fragrance", "niacinamide"]
        hits = allergen_hits(tokens, ["fragrance"])
        assert len(hits) == 1
        cat, matched = hits[0]
        assert cat == "fragrance"
        assert "fragrance" in matched

    def test_no_hits_when_clean(self):
        tokens = ["glycerin", "water", "niacinamide", "ceramide np"]
        hits = allergen_hits(tokens, ["fragrance", "parabens", "sulfates"])
        assert hits == []

    def test_multiple_categories(self):
        tokens = ["glycerin", "methylparaben", "parfum", "water"]
        hits = allergen_hits(tokens, ["fragrance", "parabens"])
        hit_cats = [h[0] for h in hits]
        assert "fragrance" in hit_cats
        assert "parabens" in hit_cats

    def test_unknown_category_skipped(self):
        tokens = ["glycerin", "water"]
        hits = allergen_hits(tokens, ["nonexistent_category"])
        assert hits == []

    def test_substring_match(self):
        tokens = ["glycerin", "alcohol denat.", "water"]
        hits = allergen_hits(tokens, ["drying_alcohol"])
        assert len(hits) == 1
