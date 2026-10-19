"""Build the frozen canonical corpus from the raw gzip files.

Sampling rule (see docs/DECISIONS.md): product-level. Valid, exact-deduplicated reviews are
grouped by parent_asin; the sorted parent list is shuffled with a fixed seed and products are
taken whole (all of their reviews, no per-product cap) until at least TARGET_REVIEWS reviews
are selected. Matching metadata is joined on parent_asin.

Outputs (git-ignored): data/corpus/reviews.jsonl, data/corpus/metadata.jsonl
Manifest (committed): manifests/corpus_manifest.json

Run: uv run python -m rag_assessment.corpus
"""

import gzip
import hashlib
import json
import random
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW_REVIEWS = ROOT / "data/raw/Health_and_Personal_Care.jsonl.gz"
RAW_META = ROOT / "data/raw/meta_Health_and_Personal_Care.jsonl.gz"
CORPUS_DIR = ROOT / "data/corpus"
MANIFEST = ROOT / "manifests/corpus_manifest.json"
RAW_MANIFEST = ROOT / "manifests/raw_sources.json"

TARGET_REVIEWS = 25_000
SEED = 42


def is_valid(review: dict) -> bool:
    """A review is usable if it has a non-empty text or title."""
    return bool((review.get("text") or "").strip() or (review.get("title") or "").strip())


def dup_key(review: dict) -> tuple:
    """Exact-duplicate key: same user, item, time, rating and identical title/text."""
    return (
        review.get("user_id"),
        review.get("asin"),
        review.get("timestamp"),
        review.get("rating"),
        review.get("title"),
        review.get("text"),
    )


def review_source_id(raw_line: int) -> str:
    return f"r{raw_line:06d}"


def meta_source_id(parent_asin: str) -> str:
    return f"m-{parent_asin}"


def select_products(counts: dict[str, int], target: int = TARGET_REVIEWS, seed: int = SEED) -> list[str]:
    parents = sorted(counts)
    random.Random(seed).shuffle(parents)
    chosen, total = [], 0
    for p in parents:
        chosen.append(p)
        total += counts[p]
        if total >= target:
            return chosen
    raise ValueError(f"only {total} valid reviews available, need {target}")


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def write_jsonl(path: Path, records: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")


def build() -> dict:
    # Pass 1: validity, exact dedup, per-product counts. Keep the first occurrence of each
    # duplicate and remember the raw line numbers of the later copies as provenance.
    first_line: dict[tuple, int] = {}
    duplicate_lines: dict[int, list[int]] = defaultdict(list)
    counts: dict[str, int] = defaultdict(int)
    stats = {"raw_lines": 0, "parse_errors": 0, "invalid_empty": 0, "exact_duplicates": 0}
    with gzip.open(RAW_REVIEWS, "rt", encoding="utf-8") as fh:
        for i, line in enumerate(fh):
            stats["raw_lines"] += 1
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                stats["parse_errors"] += 1
                continue
            if not is_valid(r):
                stats["invalid_empty"] += 1
                continue
            k = dup_key(r)
            if k in first_line:
                stats["exact_duplicates"] += 1
                duplicate_lines[first_line[k]].append(i)
                continue
            first_line[k] = i
            counts[r["parent_asin"]] += 1
    keep_lines = set(first_line.values())
    stats["valid_unique_reviews"] = len(keep_lines)
    stats["products_with_valid_reviews"] = len(counts)

    chosen = select_products(counts)
    chosen_set = set(chosen)

    # Pass 2: extract the selected reviews.
    reviews = []
    with gzip.open(RAW_REVIEWS, "rt", encoding="utf-8") as fh:
        for i, line in enumerate(fh):
            if i not in keep_lines:
                continue
            r = json.loads(line)
            if r["parent_asin"] not in chosen_set:
                continue
            reviews.append({"source_id": review_source_id(i), "source_type": "review", "raw_line": i, "duplicate_raw_lines": duplicate_lines.get(i, []), **r})

    # Metadata join on parent_asin; reviews without metadata would be kept and flagged.
    metadata = {}
    with gzip.open(RAW_META, "rt", encoding="utf-8") as fh:
        for i, line in enumerate(fh):
            m = json.loads(line)
            p = m["parent_asin"]
            if p in chosen_set:
                if p in metadata:
                    raise ValueError(f"multiple metadata rows for {p}; define a dedup rule first")
                metadata[p] = {"source_id": meta_source_id(p), "source_type": "metadata", "raw_line": i, **m}
    for r in reviews:
        r["has_metadata"] = r["parent_asin"] in metadata

    reviews.sort(key=lambda r: r["source_id"])
    meta_records = sorted(metadata.values(), key=lambda m: m["source_id"])

    CORPUS_DIR.mkdir(parents=True, exist_ok=True)
    reviews_path, meta_path = CORPUS_DIR / "reviews.jsonl", CORPUS_DIR / "metadata.jsonl"
    write_jsonl(reviews_path, reviews)
    write_jsonl(meta_path, meta_records)

    per_product = sorted((counts[p] for p in chosen), reverse=True)
    manifest = {
        "sampling": {
            "unit": "product (parent_asin)",
            "rule": "shuffle sorted parent_asins with seed, take all valid unique reviews per product until >= target",
            "per_product_cap": None,
            "seed": SEED,
            "target_reviews": TARGET_REVIEWS,
            "validity": "non-empty text or title",
            "dedup": "exact match on (user_id, asin, timestamp, rating, title, text); first occurrence kept",
        },
        "raw_sources": json.loads(RAW_MANIFEST.read_text())["sources"],
        "raw_stats": stats,
        "corpus": {
            "reviews": len(reviews),
            "products": len(chosen),
            "metadata_records": len(meta_records),
            "reviews_without_metadata": sum(not r["has_metadata"] for r in reviews),
            "largest_product_reviews": per_product[0],
            "largest_product_share": round(per_product[0] / len(reviews), 4),
            "top10_products_share": round(sum(per_product[:10]) / len(reviews), 4),
            "products_with_1_review": sum(c == 1 for c in per_product),
            "products_with_10plus_reviews": sum(c >= 10 for c in per_product),
        },
        "files": {
            "data/corpus/reviews.jsonl": sha256_of(reviews_path),
            "data/corpus/metadata.jsonl": sha256_of(meta_path),
        },
        "selected_parent_asins_in_selection_order": chosen,
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


if __name__ == "__main__":
    m = build()
    print(json.dumps({k: v for k, v in m.items() if k != "selected_parent_asins_in_selection_order"}, indent=2))
