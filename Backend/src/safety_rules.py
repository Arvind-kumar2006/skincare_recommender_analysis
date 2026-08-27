from src.config import ALLERGEN_CATEGORIES


def allergen_hits(
    tokens: list[str],
    avoid_list: list[str],
) -> list[tuple[str, list[str]]]:
    hits: list[tuple[str, list[str]]] = []
    for cat in avoid_list:
        keywords = ALLERGEN_CATEGORIES.get(cat, [])
        matched = [tok for tok in tokens if any(kw in tok for kw in keywords)]
        if matched:
            hits.append((cat, matched))
    return hits
