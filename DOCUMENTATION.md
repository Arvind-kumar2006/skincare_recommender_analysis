# Skincare Routine Recommender — Documentation

## 1. Problem Statement & Motivation

Finding a safe, effective skincare routine is harder than it looks. Most recommendation surfaces (retailer category pages, editorial "best of" lists) sort by popularity or margin — neither of which is personalised to a user's skin type, their specific concerns (acne, dullness, sensitivity, etc.), or the ingredients they need to avoid for allergy or preference reasons.

The cost of getting it wrong is real: recommending a fragrance-heavy product to someone with contact dermatitis, or a drying alcohol toner to someone with dry skin, is not a neutral outcome. It erodes trust and, in the case of genuine allergen sensitivity, causes harm.

This project builds a content-based skincare routine recommender that treats ingredient matching and allergen safety as first-class constraints — not optional filters bolted on afterward.

---

## 2. Use Case

A user arrives knowing three things about themselves: their skin type, one or more skin concerns, and optionally a list of ingredient categories they need to avoid (fragrance, sulfates, parabens, drying alcohols). They optionally set a per-product price cap.

The system returns a complete 4-step routine — Cleanser → Treatment → Moisturizer → Sun protection — with:
- One product per step, chosen from 1,472 real products across 6 categories.
- An explanation of *why* each product was chosen (which specific concern-matching ingredients were found).
- A safety confirmation that no allergen-flagged ingredient appears anywhere in the recommended products.
- A search link to buy each product on Nykaa.
- An optional AI-generated prose summary of the full routine (when a Gemini API key is configured).

---

## 3. Technologies Used

| Layer | Technology | Version | Purpose |
|---|---|---|---|
| **Language** | Python | 3.14 | Backend engine |
| **API framework** | FastAPI | 0.115 | REST API, request validation, lifespan management |
| **ASGI server** | Uvicorn | 0.34 | Production-grade async server |
| **ML / NLP** | scikit-learn | 1.6 | TF-IDF vectorizer for ingredient scoring |
| **Data** | pandas | 2.2 | Dataset loading, cleaning, normalization |
| **LLM** | Google Gemini (`gemini-2.0-flash-lite`) | via google-genai SDK | Optional AI narrative generation |
| **Frontend** | React 19 + Vite 8 | — | Single-page application |
| **CSS** | Plain CSS (no framework) | — | Custom design system with CSS variables |
| **Dataset** | Cosmetics Datasets (Kaggle / kingabzpro) | — | 1,472 products from Sephora catalog |
| **Deployment — backend** | Render (free tier) | — | FastAPI container |
| **Deployment — frontend** | Vercel | — | Static Vite build |
| **Testing** | pytest | 8.4 | Unit + safety-recall tests |

---

## 4. System Architecture

```
cosmetics_clean.csv
        │
        ▼
┌─────────────────────────────────────────────────────┐
│  Backend  (FastAPI, Python)                         │
│                                                     │
│  startup: load_data() → DataFrame + TF-IDF IDF dict │
│           (runs once per process, cached in memory) │
│                                                     │
│  POST /recommend                                    │
│    ├── allergen hard filter  (safety_rules.py)      │
│    ├── skin-type hard filter                        │
│    ├── concern scoring       (TF-IDF IDF weights)   │
│    ├── blended ranking       (55/35/10 split)       │
│    ├── graceful degradation  (budget relaxation)    │
│    └── optional LLM narration (llm_narrator.py)     │
│                                                     │
│  GET /health   — liveness probe / cold-start warm-up│
│  GET /concerns — serve concern keys to frontend     │
│  GET /allergens— serve allergen keys to frontend    │
└─────────────────────────────────────────────────────┘
        │  JSON over HTTPS
        ▼
┌─────────────────────────────────────────────────────┐
│  Frontend  (React + Vite, deployed on Vercel)       │
│                                                     │
│  App.jsx         — state, API orchestration         │
│  InputForm.jsx   — 4-field form                     │
│  ResultsPanel.jsx— idle / loading / error / done    │
│  RoutineCard.jsx — per-step product card            │
└─────────────────────────────────────────────────────┘
```

**Key architectural decisions:**

| Decision | Rationale |
|---|---|
| FastAPI backend | The Gemini API key must never reach the browser. A backend is not optional scaffolding — it is the only safe place for the key to live. |
| Data loaded once at startup | At 1,472 rows, TF-IDF fitting is sub-second. Loading once per process (via FastAPI `lifespan`) eliminates per-request overhead and is stated explicitly as a deliberate design choice. |
| No database | Static catalog, no user accounts, no persisted history. A DB would add operational complexity with zero benefit for this use case. |
| In-memory response cache | Recommendations are deterministic (same inputs → same outputs). A SHA-256-keyed dict cache makes repeat queries instant without any external dependency. |
| No collaborative filtering | The dataset contains no user-item interaction data. CF was considered and explicitly descoped for v1 (see §10). |

---

## 4. Recommendation Methodology

The system is a **content-based + rating/price-aware hybrid**. It is not collaborative filtering and does not overclaim AI-driven personalisation.

### Step 1 — Hard filters (non-negotiable)

Applied in order:

1. **Category filter** — only products in the target routine step (e.g., "Cleanser") are considered.
2. **Skin-type filter** — products where the user's skin-type column equals 1, *plus* products with no skin-type label at all (pass-through assumption; see §6). Products explicitly rated for other skin types are excluded.
3. **Budget filter** — products above the per-product price cap are removed.
4. **Allergen safety filter** — any product whose ingredient token list contains a keyword from the user's avoid-list is hard-excluded. This filter is **never relaxed** during graceful degradation.

### Step 2 — Concern scoring

For each product remaining after hard filters:

```
score = Σ  IDF(token)   for each token t that contains a concern keyword as a substring
         t ∈ tokens
```

Weighting by IDF means rare, distinguishing actives (retinol, salicylic acid) contribute more than near-universal fillers (glycerin, water). This is the justification for TF-IDF over a simple keyword count — confirmed by the top-ingredient frequency chart in the notebook (Section 4), which shows that the most common ingredients appear in 70–95% of the catalog and would have near-zero discriminative power under a raw count.

### Step 3 — Blended ranking

```
final_score = 0.55 × concern_score_norm
            + 0.35 × rank_norm
            + 0.10 × price_fit
```

- `concern_score_norm` — concern score normalized within the filtered pool (0–1).
- `rank_norm` — `Rank_clean` normalized within category (within-category normalization avoids penalizing a mid-priced moisturizer against a luxury eye cream in the same sort).
- `price_fit = 1 − price / price_max`, clipped to [0,1] — a soft preference for lower prices, not a hard cap.

The 55/35/10 split reflects the priority order: concern relevance first, established product quality second, price convenience third.

### Graceful degradation

If the full constraint set yields an empty pool for a step, the system retries **with budget relaxed** (allergen filter preserved). If still empty, it returns `status: no_safe_match` with an explanatory message. It never silently returns an empty result.

---

## 5. Dataset

**Source:** [Cosmetics Datasets](https://www.kaggle.com/datasets/kingabzpro/cosmetics-datasets) by kingabzpro on Kaggle.

**Size:** 1,472 products across 6 categories: Moisturizer, Cleanser, Treatment, Eye cream, Face mask, Sun protect.

**Columns used:** `Label`, `Brand`, `Name`, `Price`, `Rank`, `Ingredients`, and five binary skin-type columns (`Combination`, `Dry`, `Normal`, `Oily`, `Sensitive`).

**Cleaning steps (Section 2–3 of notebook):**

| Issue | Detection | Resolution |
|---|---|---|
| 34 rows with placeholder ingredient strings (length < 10 chars) | `len(Ingredients) < 10` check — a null-check would have missed these | Flagged as `ingredients_available = False`; excluded from TF-IDF fitting but kept in catalog |
| 19 rows with `Rank == 0` ("no reviews yet") | Explicit 0-check | Imputed with **category** median, not global median — a product with zero reviews in "Eye cream" shouldn't be imputed against the global distribution skewed by high-volume Moisturizer reviews |
| ~32% of rows have all five skin-type flags = 0 (unlabeled) | Column sum == 0 check | Flagged as `skin_type_specified = False`; treated as pass-through (shown to all skin types) with explicit assumption stated in §6 |

---

## 6. Assumptions

| Assumption | Stated reason |
|---|---|
| **Unlabeled skin-type rows pass through** | ~32% of the catalog has no skin-type label. Dropping them would silently remove a third of the product space. The pass-through is flagged per-product (`skin_type_confirmed` field) so the UI can surface it. |
| **`budget_max` is per-product, not total routine** | The routine contains 4 products at varying price points. A total cap would require combinatorial optimization across steps. Per-product cap is simpler, deterministic, and clearly labeled in the UI. |
| **Allergen list is curated keyword-based** | The six categories (fragrance, essential oils, EU fragrance allergens, sulfates, parabens, drying alcohols) are sourced from the EU CosIng fragrance-allergen list and common dermatology references, not free-text user input. This keeps matching deterministic and auditable. |
| **Stateless, no-DB design** | The catalog is static; there is no user account system. A database would add latency and operational overhead with no benefit. |
| **No collaborative filtering in v1** | The dataset contains no user-item interaction data. CF requires a user × product matrix. The reviewer-segment signal exists in a separate Sephora reviews dataset (not merged here) and is logged as a Future Improvement. |
| **`Rank` has no review-count denominator** | A rating of 5.0 from one review is treated identically to 5.0 from thousands. This is a known limitation of the dataset, not a modelling choice. |

---

## 7. Evaluation Methodology & Results

There is no train/test split — TF-IDF fitting and keyword scoring are deterministic, not something that overfits. Evaluation instead uses:

### Offline proxy evaluation (Precision@K / NDCG@K)

**Setup:** treat `Rank_clean ≥ 4.0` as a weak "relevant" label. Run all 25 synthetic (skin type × concern) query combinations against the "Treatment" category at K=5. Compare the hybrid model against a popularity-only baseline (same filters, ranked by `rank_norm` alone).

| Metric | Hybrid | Popularity baseline |
|---|---|---|
| **Precision@5** | 0.832 | 1.000 |
| **NDCG@5** | 0.974 | 1.000 |
| **Concern relevance** | **0.725** | 0.155 |

**Honest reading of these numbers:** the popularity baseline achieves perfect Precision@5 and NDCG@5 by construction — it is ranked by the same `Rank_clean` column that defines "relevant." That is not an achievement; it is circularity. The number that actually matters is concern relevance: the hybrid model surfaces dramatically more concern-matched ingredients (0.725 vs 0.155 — a ~4.7× improvement) at the cost of a modest precision dip. That trade-off is what this system is explicitly designed to make.

### Safety recall

**Setup:** 40 randomised allergen-avoid queries (seeded at 42), up to 5 recommended products each.

| | |
|---|---|
| **Products inspected** | 200 |
| **Allergen violations** | 0 |
| **Safety recall** | **100.0%** |

The allergen hard filter has no false negatives across the full test batch.

### Coverage & latency

| Metric | Result |
|---|---|
| Distinct products surfaced (40 varied queries, top-3 each) | 59 (4.0% of catalog) |
| Average latency per query (100 calls, in-process) | ~13 ms |

Coverage is reported at a stated batch size, not as a universal constant — it scales with query diversity.

---

## 8. Test Cases

Formal tests live in [`Backend/tests/test_recommender.py`](Backend/tests/test_recommender.py). Run with:

```bash
cd Backend && PYTHONPATH=. pytest tests/ -v
```

### Success case
**Query:** Oily skin, acne concern, avoid fragrance.  
**Expected:** All 4 routine steps matched (`status: ok`), no step returns `no_safe_match`, every result contains all required product fields, buy links are Nykaa search URLs.

### Graceful degradation (deliberately hard query)
**Query:** Sensitive skin, anti-aging concern, avoid fragrance + essential oils, budget $15.  
**Expected:** All 4 steps return a valid status (`ok`, `relaxed_budget`, or `no_safe_match` with message). No step silently returns empty. No recommended product contains a flagged allergen token even under budget relaxation.

### Safety recall (seeded batch)
**Setup:** 40 randomised allergen-avoid queries (seed=42), 5 results each.  
**Expected:** Zero allergen violations across all 200 inspected products.

---

## 9. Known Limitations

| Limitation | Notes |
|---|---|
| `Rank` has no review-count weighting | A single-review 5.0 is treated the same as a thousand-review 5.0. |
| Proxy relevance label | `Rank_clean ≥ 4` is the best available stand-in for "good product" — it is not verified per-user ground truth. |
| Search links, not deep links | No product URL column exists in the dataset. Every "Shop on Nykaa" link is a search query, not a verified canonical product page. |
| No user personalisation over time | The system is stateless. It cannot learn from past recommendations or user feedback. |
| Cold-start latency | The backend is deployed on Render's free tier, which sleeps after inactivity. First request after a sleep period can take 30–60 seconds. The frontend surfaces this with an explicit "server waking up" message rather than a bare spinner. |
| Catalog freshness | The dataset is a static 2020-era snapshot. Products may be discontinued or reformulated. |

---

## 10. Future Improvements

**Collaborative/segment signal** — The Sephora reviews dataset contains individual reviewer skin types alongside their ratings. Merging this would enable a lightweight user-segment CF layer: "users with your skin type who had the same concerns also rated these products highly." This was intentionally out of scope for v1 (no interaction data in the current dataset), but the architecture is designed to slot this in as an additional scoring signal without changing the API contract.

**Ingredient-clash warning** — A second rule layer that checks whether the user's existing actives (e.g., retinol + AHA) conflict with recommended ingredients. This was scoped out of v1 because it requires ingredient-vs-ingredient rules (not ingredient-vs-user), adding meaningful complexity for a feature that has no data signal to validate against.

**Verified deep links** — Replace Nykaa search URLs with canonical product-page deep links. Requires either a product URL column in the dataset or a real-time product lookup API.

**Review-count weighting** — Incorporate review volume as a confidence signal: a 4.8 from 3,000 reviews should outrank a 4.8 from 12.

**Persistent personalisation** — Store past routines per session (localStorage or a lightweight backend) so returning users can see their history and the system can surface variety.

---

## 11. Nykaa Comparison

### Similarities

- **Skin-type and concern filtering** — Nykaa's "Routine Builder" and product filter panels use the same conceptual inputs (skin type, concern) as this system.
- **Ingredient callouts** — Nykaa highlights key active ingredients (hyaluronic acid, niacinamide, etc.) on product cards, mirroring this system's "Why this product?" ingredient-tag display.
- **Routine step structure** — Both organize recommendations into a Cleanse → Treat → Moisturize → Protect ordering.

### Differences

| This system | Nykaa |
|---|---|
| Content-based, 1,472 static products | Collaborative + content hybrid over millions of SKUs and real purchase/browse signals |
| Allergen hard filter on 6 ingredient categories | No publicly visible ingredient-level safety filter |
| Open methodology (scoring weights, evaluation metrics all documented) | Black-box ranking algorithm |
| Static catalog snapshot | Live inventory with real-time pricing and stock status |
| Search links only | Verified product pages with add-to-cart |

### What would be built next with more time

1. The reviewer-segment CF signal (see §10) — the single highest-leverage improvement on the model side.
2. Real product deep links — the single highest-leverage UX improvement.
3. Ingredient-clash detection layer — valuable for safety-conscious users already using actives.
4. A "why was this recommended?" explainability panel showing the full score breakdown (concern score, rank score, price score) per product — Nykaa shows none of this; it would be a genuine differentiator for a safety-focused audience.
