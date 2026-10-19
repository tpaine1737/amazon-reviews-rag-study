"""Evidence for the sampling decision: compare three 25k-review sampling rules on the real data.

A  review-level SHA-256 priority (adopted, corpus-policy-v1)
B  product-level, random.Random(42).shuffle of parent_asins, whole products (Stage 1 corpus)
C  product-level, SHA-256 priority of parent_asins, whole products

All three use the same eligible, exact-byte-unique review universe. Writes
manifests/sampling_comparison.json.

Run: uv run python scripts/sampling_comparison.py
"""

import gzip
import hashlib
import json
import random
from collections import Counter
from pathlib import Path

from rag_assessment.corpus import (
    CATEGORY,
    RAW_META,
    RAW_REVIEWS,
    SEED,
    TARGET_REVIEWS,
    fingerprint,
    normalized_review_text,
    sampling_priority,
    strict_loads,
    strip_terminal_newline,
    usable_parent,
)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "manifests/sampling_comparison.json"
PRODUCT_NAMESPACE = "aimultiple-stage2-product-sampling-v1"


def universe() -> list[tuple[str, str]]:
    seen, rows = set(), []
    with gzip.open(RAW_REVIEWS, "rb") as fh:
        for raw in fh:
            line = strip_terminal_newline(raw)
            obj = strict_loads(line.decode("utf-8"))
            nt, nx, _ = normalized_review_text(obj)
            if not usable_parent(obj.get("parent_asin")) or not (nt or nx):
                continue
            fp = fingerprint(line)
            if fp not in seen:
                seen.add(fp)
                rows.append((fp, obj["parent_asin"]))
    return rows


def stats(per_parent: dict[str, int], meta_parents: set[str]) -> dict:
    c = sorted(per_parent.values(), reverse=True)
    total = sum(c)
    return {
        "reviews": total,
        "parents": len(c),
        "parents_2plus": sum(x >= 2 for x in c),
        "parents_3plus": sum(x >= 3 for x in c),
        "parents_5plus": sum(x >= 5 for x in c),
        "parents_10plus": sum(x >= 10 for x in c),
        "parents_with_metadata_and_3plus": sum(1 for p, n in per_parent.items() if n >= 3 and p in meta_parents),
        "largest_parent_share": round(c[0] / total, 4),
        "top10_parent_share": round(sum(c[:10]) / total, 4),
    }


def whole_products(order: list[str], per: Counter) -> dict[str, int]:
    chosen, total = {}, 0
    for p in order:
        chosen[p] = per[p]
        total += per[p]
        if total >= TARGET_REVIEWS:
            break
    return chosen


def main() -> None:
    rows = universe()
    with gzip.open(RAW_META, "rt", encoding="utf-8") as fh:
        meta_parents = {json.loads(line)["parent_asin"] for line in fh}
    per = Counter(p for _, p in rows)

    ranked = sorted(rows, key=lambda r: (sampling_priority(r[0]), r[0]))[:TARGET_REVIEWS]
    a = Counter(p for _, p in ranked)
    parents = sorted(per)
    shuffled = parents[:]
    random.Random(42).shuffle(shuffled)
    hashed = sorted(parents, key=lambda p: hashlib.sha256(f"{PRODUCT_NAMESPACE}\n{CATEGORY}\n{SEED}\n{p}\n".encode()).hexdigest())

    result = {
        "universe": {"eligible_unique_reviews": len(rows), "parents": len(per)},
        "A_review_level_sha256 (adopted)": stats(a, meta_parents),
        "B_product_level_random_shuffle (stage-1 corpus)": stats(whole_products(shuffled, per), meta_parents),
        "C_product_level_sha256": stats(whole_products(hashed, per), meta_parents),
    }
    OUT.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
