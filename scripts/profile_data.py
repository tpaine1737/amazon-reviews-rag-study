"""Profile the raw files and simulate product-level sampling before freezing the corpus.

Streams both gzip files once, applies the validity / exact-duplicate rules used by the corpus
builder, and writes summary statistics to manifests/data_profile.json.
"""

import gzip
import json
import statistics
from collections import Counter
from pathlib import Path

from rag_assessment.corpus import dup_key, is_valid, select_products

ROOT = Path(__file__).resolve().parents[1]
REVIEWS = ROOT / "data/raw/Health_and_Personal_Care.jsonl.gz"
META = ROOT / "data/raw/meta_Health_and_Personal_Care.jsonl.gz"
OUT = ROOT / "manifests/data_profile.json"
TARGET_REVIEWS = 25_000
SEED = 42


def pct(values: list[int], q: float) -> int:
    s = sorted(values)
    return s[min(len(s) - 1, int(q * len(s)))]


def main() -> None:
    lines = parse_errors = empty = dups = 0
    seen: set[tuple] = set()
    per_parent: Counter[str] = Counter()
    text_tokens: list[int] = []
    with gzip.open(REVIEWS, "rt", encoding="utf-8") as fh:
        for line in fh:
            lines += 1
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                parse_errors += 1
                continue
            if not is_valid(r):
                empty += 1
                continue
            k = dup_key(r)
            if k in seen:
                dups += 1
                continue
            seen.add(k)
            per_parent[r["parent_asin"]] += 1
            text_tokens.append(len((r.get("text") or "").split()))

    meta_parents: Counter[str] = Counter()
    meta_lines = 0
    with gzip.open(META, "rt", encoding="utf-8") as fh:
        for line in fh:
            meta_lines += 1
            meta_parents[json.loads(line)["parent_asin"]] += 1

    counts = list(per_parent.values())
    valid = sum(counts)

    # Product-level sampling simulation: shuffle sorted parents with a fixed seed, take all
    # valid reviews of each product until the cumulative count reaches the target.
    chosen = select_products(per_parent, TARGET_REVIEWS, SEED)
    total = sum(per_parent[p] for p in chosen)
    chosen_counts = [per_parent[p] for p in chosen]
    top = sorted(chosen, key=lambda p: -per_parent[p])[:10]

    # Review-level sampling, for comparison: expected distinct products if 25k of the valid
    # reviews were drawn uniformly without replacement.
    frac = TARGET_REVIEWS / valid
    exp_products = sum(1 - (1 - frac) ** c for c in counts)

    profile = {
        "reviews_raw_lines": lines,
        "reviews_parse_errors": parse_errors,
        "reviews_empty_text_and_title": empty,
        "reviews_exact_duplicates": dups,
        "reviews_valid_unique": valid,
        "review_text_words": {"median": statistics.median(text_tokens), "p90": pct(text_tokens, 0.9), "p99": pct(text_tokens, 0.99), "max": max(text_tokens)},
        "products_with_reviews": len(per_parent),
        "reviews_per_product": {"median": statistics.median(counts), "mean": round(valid / len(counts), 2), "p90": pct(counts, 0.9), "p99": pct(counts, 0.99), "max": max(counts), "share_with_1_review": round(sum(c == 1 for c in counts) / len(counts), 3)},
        "metadata_lines": meta_lines,
        "metadata_unique_parents": len(meta_parents),
        "metadata_parents_with_multiple_rows": sum(c > 1 for c in meta_parents.values()),
        "review_products_with_metadata": round(sum(p in meta_parents for p in per_parent) / len(per_parent), 4),
        "product_level_simulation": {
            "seed": SEED,
            "products": len(chosen),
            "reviews": total,
            "reviews_per_product": {"median": statistics.median(chosen_counts), "mean": round(total / len(chosen), 2), "max": max(chosen_counts)},
            "products_with_1_review": sum(c == 1 for c in chosen_counts),
            "products_with_10plus_reviews": sum(c >= 10 for c in chosen_counts),
            "products_with_50plus_reviews": sum(c >= 50 for c in chosen_counts),
            "top10_products_review_share": round(sum(per_parent[p] for p in top) / total, 3),
            "top10_products": [[p, per_parent[p], p in meta_parents] for p in top],
            "metadata_coverage": round(sum(p in meta_parents for p in chosen) / len(chosen), 4),
        },
        "review_level_simulation": {"expected_distinct_products": round(exp_products), "mean_reviews_per_product": round(TARGET_REVIEWS / exp_products, 2)},
    }
    OUT.write_text(json.dumps(profile, indent=2) + "\n")
    print(json.dumps(profile, indent=2))


if __name__ == "__main__":
    main()
