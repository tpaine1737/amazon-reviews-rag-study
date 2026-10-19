"""Build and freeze the canonical corpus from the raw gzip files (policy corpus-policy-v1).

Sampling (docs/data_policy.md): review-level. Every eligible, exact-byte-unique raw review line gets
a SHA-256 priority; the 25,000 lowest priorities form the corpus and the next 5,000 an ordered
reserve that is not part of the corpus. Metadata is attached afterwards by a left lookup on
parent_asin. Raw values are kept untouched; normalised (norm-v1) and masked (exposure-v1) views
are stored next to them.

Outputs
  git-ignored: data/corpus/reviews.jsonl, data/corpus/metadata.jsonl
  committed:   manifests/corpus_manifest.json (static content contract + corpus fingerprint),
               manifests/build_record.json, manifests/quality_summary.json,
               manifests/selected_review_ids.txt, manifests/selected_parent_ids.txt,
               manifests/reserve_review_ids.txt, manifests/duplicate_aliases.jsonl,
               manifests/exclusions.jsonl

Run: uv run python -m rag_assessment.corpus
"""

import gzip
import hashlib
import json
import math
import platform
import re
import statistics
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from rag_assessment.text import EXPOSURE_VERSION, NORMALIZATION_VERSION, mask, normalize

ROOT = Path(__file__).resolve().parents[2]
RAW_REVIEWS = ROOT / "data/raw/Health_and_Personal_Care.jsonl.gz"
RAW_META = ROOT / "data/raw/meta_Health_and_Personal_Care.jsonl.gz"
RAW_MANIFEST = ROOT / "manifests/raw_sources.json"
CORPUS_DIR = ROOT / "data/corpus"
MANIFESTS = ROOT / "manifests"

POLICY_VERSION = "corpus-policy-v1"
CATEGORY = "Health_and_Personal_Care"
SAMPLING_NAMESPACE = "aimultiple-stage2-review-sampling-v1"
SEED = "42"
TARGET_REVIEWS = 25_000
RESERVE_REVIEWS = 5_000
# Plausible review times: the release covers May 1996 - Sep 2023 (epoch milliseconds).
TIME_MIN_MS = int(datetime(1996, 5, 1, tzinfo=timezone.utc).timestamp() * 1000)
TIME_MAX_MS = int(datetime(2023, 10, 1, tzinfo=timezone.utc).timestamp() * 1000)
_PARENT_ID = re.compile(r"[^\s\x00-\x1f\x7f]+")


class HardGateError(RuntimeError):
    pass


# --- identifiers -------------------------------------------------------------------------------

def strip_terminal_newline(raw: bytes) -> bytes:
    if raw.endswith(b"\r\n"):
        return raw[:-2]
    if raw.endswith(b"\n"):
        return raw[:-1]
    return raw


def fingerprint(line: bytes) -> str:
    return hashlib.sha256(line).hexdigest()


def sampling_priority(fp: str) -> str:
    return hashlib.sha256(f"{SAMPLING_NAMESPACE}\n{CATEGORY}\n{SEED}\n{fp}\n".encode("ascii")).hexdigest()


def review_source_id(line: int) -> str:
    """Short generated ID: 1-based physical line in the frozen review stream (not an Amazon ID)."""
    return f"r{line:06d}"


def meta_source_id(parent_asin: str) -> str:
    return f"m-{parent_asin}"


def dumps(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


# --- strict parsing and field rules ------------------------------------------------------------

def _no_duplicate_keys(pairs):
    keys = [k for k, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate JSON key")
    return dict(pairs)


def _reject_constant(name):
    raise ValueError(f"non-finite number {name}")


def strict_loads(text: str):
    return json.loads(text, object_pairs_hook=_no_duplicate_keys, parse_constant=_reject_constant)


def usable_parent(v) -> bool:
    return isinstance(v, str) and bool(_PARENT_ID.fullmatch(v))


def _text_status(obj: dict, key: str, normalized: str | None) -> str:
    if key not in obj:
        return "absent"
    if obj[key] is None:
        return "null"
    if not isinstance(obj[key], str):
        return "invalid"
    return "present" if normalized else "empty"


def _number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _status(obj: dict, key: str, valid) -> str:
    if key not in obj:
        return "absent"
    if obj[key] is None:
        return "null"
    return "valid" if valid(obj[key]) else "invalid"


def normalized_review_text(obj: dict) -> tuple[str, str, dict]:
    title = obj.get("title") if isinstance(obj.get("title"), str) else ""
    text = obj.get("text") if isinstance(obj.get("text"), str) else ""
    nt, st = normalize(title)
    nx, sx = normalize(text)
    return nt, nx, {"title": st, "text": sx}


# --- record builders ---------------------------------------------------------------------------

def build_review_record(line_no: int, obj: dict, fp: str, priority: str, stream_sha: str, aliases: list[int], meta_ids: list[str]) -> dict:
    nt, nx, steps = normalized_review_text(obj)
    et, mt = mask(nt)
    ex, mx = mask(nx)
    ts = obj.get("timestamp")
    ts_status = _status(obj, "timestamp", lambda v: isinstance(v, int) and not isinstance(v, bool))
    if ts_status == "valid" and not TIME_MIN_MS <= ts < TIME_MAX_MS:
        ts_status = "out_of_range"
    asin = obj.get("asin")
    return {
        "source_id": review_source_id(line_no),
        "source_type": "review",
        "locator": {"source": "reviews", "line": line_no, "stream_sha256": stream_sha},
        "raw_fingerprint": fp,
        "sampling_priority": priority,
        "duplicate_lines": aliases,
        "raw": obj,
        "normalized": {"title": nt, "text": nx},
        "normalization_steps": steps,
        "exposure": {
            "title": et,
            "text": ex,
            "masks": [{"field": "title", **m} for m in mt] + [{"field": "text", **m} for m in mx],
        },
        "field_status": {
            "title": _text_status(obj, "title", nt),
            "text": _text_status(obj, "text", nx),
            "rating": _status(obj, "rating", lambda v: _number(v) and 1 <= v <= 5),
            "timestamp": ts_status,
            "helpful_vote": _status(obj, "helpful_vote", lambda v: isinstance(v, int) and not isinstance(v, bool) and v >= 0),
            "verified_purchase": _status(obj, "verified_purchase", lambda v: isinstance(v, bool)),
            "asin": "valid" if isinstance(asin, str) and asin else "variant_unknown",
            "user_id": "present" if isinstance(obj.get("user_id"), str) and obj["user_id"] else "absent",
        },
        "typed": {
            "rating": float(obj["rating"]) if _number(obj.get("rating")) and 1 <= obj["rating"] <= 5 else None,
            "timestamp_ms": ts if ts_status == "valid" else None,
            "review_date_utc": datetime.fromtimestamp(ts / 1000, tz=timezone.utc).date().isoformat() if ts_status == "valid" else None,
            "helpful_vote": obj["helpful_vote"] if isinstance(obj.get("helpful_vote"), int) and not isinstance(obj.get("helpful_vote"), bool) and obj["helpful_vote"] >= 0 else None,
            "verified_purchase": obj["verified_purchase"] if isinstance(obj.get("verified_purchase"), bool) else None,
        },
        "metadata_source_ids": meta_ids,
        "metadata_match_status": "matched" if meta_ids else "missing",
        "versions": {"policy": POLICY_VERSION, "normalization": NORMALIZATION_VERSION, "exposure": EXPOSURE_VERSION},
    }


def _norm_value(v, path: str, masks: list, steps: dict):
    """Normalise and mask strings inside metadata structures; keep other values as they are."""
    if isinstance(v, str):
        n, s = normalize(v)
        if s:
            steps[path] = s
        e, m = mask(n)
        masks.extend({"field": path, **x} for x in m)
        return n, e
    if isinstance(v, list):
        pairs = [_norm_value(x, f"{path}[{i}]", masks, steps) for i, x in enumerate(v)]
        return [p[0] for p in pairs], [p[1] for p in pairs]
    if isinstance(v, dict):
        pairs = {k: _norm_value(x, f"{path}.{k}", masks, steps) for k, x in sorted(v.items())}
        return {k: p[0] for k, p in pairs.items()}, {k: p[1] for k, p in pairs.items()}
    return v, v


def build_metadata_record(line_no: int, obj: dict, fp: str, stream_sha: str, aliases: list[int]) -> dict:
    masks, steps, normalized, exposure = [], {}, {}, {}
    for key in ("title", "store", "main_category", "features", "description", "details", "categories"):
        if key in obj and obj[key] is not None:
            normalized[key], exposure[key] = _norm_value(obj[key], key, masks, steps)

    def desc_status(key):
        if key not in obj:
            return "absent"
        v = obj[key]
        if v is None:
            return "null"
        if isinstance(v, str):
            return "present" if normalized.get(key) else "empty"
        if isinstance(v, (list, dict)):
            return "present" if v else "empty"
        return "invalid"

    price = obj.get("price")
    if "price" not in obj:
        price_status = "absent"
    elif price is None:
        price_status = "null"
    elif _number(price):
        price_status = "valid"
    elif isinstance(price, str) and price.strip() == "None":
        price_status = "string_none"
    else:
        price_status = "invalid"
    details = obj.get("details") if isinstance(obj.get("details"), dict) else {}
    brand = details.get("Brand")
    return {
        "source_id": meta_source_id(obj["parent_asin"]),
        "source_type": "metadata",
        "locator": {"source": "metadata", "line": line_no, "stream_sha256": stream_sha},
        "raw_fingerprint": fp,
        "duplicate_lines": aliases,
        "raw": obj,
        "normalized": normalized,
        "normalization_steps": steps,
        "exposure": {**exposure, "masks": masks},
        "field_status": {
            **{k: desc_status(k) for k in ("title", "store", "features", "description", "details", "categories")},
            "price": price_status,
            "average_rating": _status(obj, "average_rating", lambda v: _number(v) and 0 <= v <= 5),
            "rating_number": _status(obj, "rating_number", lambda v: isinstance(v, int) and not isinstance(v, bool) and v >= 0),
            "details.Brand": "present" if isinstance(brand, str) and brand.strip() else "absent",
        },
        "typed": {
            "price_usd_at_crawl": float(price) if price_status == "valid" else None,
            "average_rating": obj.get("average_rating") if _number(obj.get("average_rating")) else None,
            "rating_number": obj.get("rating_number") if isinstance(obj.get("rating_number"), int) and not isinstance(obj.get("rating_number"), bool) else None,
            "brand_from_details": brand.strip() if isinstance(brand, str) and brand.strip() else None,
        },
        "versions": {"policy": POLICY_VERSION, "normalization": NORMALIZATION_VERSION, "exposure": EXPOSURE_VERSION},
    }


# --- helpers -----------------------------------------------------------------------------------

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def write_lines(path: Path, lines) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for line in lines:
            f.write(line + "\n")


def pct(values: list, q: float):
    s = sorted(values)
    return s[min(len(s) - 1, int(q * len(s)))] if s else None


# --- build -------------------------------------------------------------------------------------

def scan_reviews() -> dict:
    """Pass 1: accounting, eligibility, exact-byte dedup and sampling priorities."""
    stream = hashlib.sha256()
    acc = Counter()
    exclusions, aliases = [], []
    first_line: dict[str, int] = {}
    eligible = []
    with gzip.open(RAW_REVIEWS, "rb") as fh:
        for n, raw in enumerate(fh, start=1):
            stream.update(raw)
            acc["physical_lines"] += 1
            line = strip_terminal_newline(raw)
            if not line.strip():
                acc["blank"] += 1
                continue
            try:
                obj = strict_loads(line.decode("utf-8"))
            except UnicodeDecodeError:
                acc["parse_failure"] += 1
                exclusions.append({"source": "reviews", "line": n, "reason": "utf8_decode_error"})
                continue
            except ValueError as e:
                acc["parse_failure"] += 1
                exclusions.append({"source": "reviews", "line": n, "reason": "json_parse_error", "detail": str(e)[:200]})
                continue
            if not isinstance(obj, dict):
                acc["nonobject"] += 1
                exclusions.append({"source": "reviews", "line": n, "reason": "not_json_object"})
                continue
            if not usable_parent(obj.get("parent_asin")):
                acc["hard_ineligible"] += 1
                exclusions.append({"source": "reviews", "line": n, "reason": "invalid_parent_asin"})
                continue
            nt, nx, _ = normalized_review_text(obj)
            if not nt and not nx:
                acc["hard_ineligible"] += 1
                exclusions.append({"source": "reviews", "line": n, "reason": "no_usable_text"})
                continue
            fp = fingerprint(line)
            if fp in first_line:
                acc["exact_duplicate_occurrences"] += 1
                aliases.append({"source": "reviews", "line": n, "retained_line": first_line[fp], "raw_fingerprint": fp})
                continue
            first_line[fp] = n
            eligible.append((sampling_priority(fp), fp, n, obj["parent_asin"]))
    acc["eligible_unique"] = len(eligible)
    return {"stream_sha256": stream.hexdigest(), "acc": acc, "exclusions": exclusions, "aliases": aliases, "eligible": eligible}


def build() -> dict:
    t0 = time.time()
    raw_manifest = json.loads(RAW_MANIFEST.read_text())["sources"]
    gates = {}
    gates["raw_archive_sha256_matches_manifest"] = (
        sha256_file(RAW_REVIEWS) == raw_manifest["reviews"]["sha256"] and sha256_file(RAW_META) == raw_manifest["metadata"]["sha256"]
    )

    scan = scan_reviews()
    acc, stream_sha = scan["acc"], scan["stream_sha256"]
    eligible = sorted(scan["eligible"])
    selected, reserve = eligible[:TARGET_REVIEWS], eligible[TARGET_REVIEWS : TARGET_REVIEWS + RESERVE_REVIEWS]
    if len(selected) < TARGET_REVIEWS:
        raise HardGateError(f"only {len(selected)} eligible unique reviews; need {TARGET_REVIEWS}")
    sel_by_line = {n: (prio, fp) for prio, fp, n, _ in selected}
    selected_parents = sorted({p for *_, p in selected})
    parent_set = set(selected_parents)

    alias_by_retained = defaultdict(list)
    for a in scan["aliases"]:
        alias_by_retained[a["retained_line"]].append(a["line"])
    verify_lines = {a["line"] for a in scan["aliases"]} | {a["retained_line"] for a in scan["aliases"]}

    # Pass 2 over the metadata file: left lookup for the selected parents.
    meta_stream = hashlib.sha256()
    meta_lines, meta_acc = defaultdict(list), Counter()
    with gzip.open(RAW_META, "rb") as fh:
        for n, raw in enumerate(fh, start=1):
            meta_stream.update(raw)
            meta_acc["physical_lines"] += 1
            line = strip_terminal_newline(raw)
            if not line.strip():
                meta_acc["blank"] += 1
                continue
            try:
                obj = strict_loads(line.decode("utf-8"))
            except ValueError:  # UnicodeDecodeError is a ValueError too
                meta_acc["quarantined"] += 1
                continue
            if not isinstance(obj, dict) or not usable_parent(obj.get("parent_asin")):
                meta_acc["quarantined"] += 1
                continue
            meta_acc["parsed_objects"] += 1
            if obj["parent_asin"] in parent_set:
                meta_lines[obj["parent_asin"]].append((n, line, obj))
    meta_sha = meta_stream.hexdigest()

    metadata_records, meta_conflicts = {}, []
    for parent, rows in meta_lines.items():
        rows.sort(key=lambda r: r[0])
        first_n, first_line, first_obj = rows[0]
        extra = [r for r in rows[1:]]
        if any(r[1] != first_line for r in extra):
            meta_conflicts.append(parent)
            continue
        metadata_records[parent] = build_metadata_record(first_n, first_obj, fingerprint(first_line), meta_sha, [r[0] for r in extra])
    gates["no_unresolved_metadata_conflicts"] = not meta_conflicts

    # Pass 3 over the review file: selected content and byte-level alias verification.
    rev_stream = hashlib.sha256()
    reviews, alias_bytes = [], {}
    with gzip.open(RAW_REVIEWS, "rb") as fh:
        for n, raw in enumerate(fh, start=1):
            rev_stream.update(raw)
            if n in verify_lines:
                alias_bytes[n] = strip_terminal_newline(raw)
            if n in sel_by_line:
                prio, fp = sel_by_line[n]
                obj = strict_loads(strip_terminal_newline(raw).decode("utf-8"))
                meta_ids = [metadata_records[obj["parent_asin"]]["source_id"]] if obj["parent_asin"] in metadata_records else []
                reviews.append(build_review_record(n, obj, fp, prio, stream_sha, sorted(alias_by_retained.get(n, [])), meta_ids))
    gates["review_stream_stable_between_passes"] = rev_stream.hexdigest() == stream_sha
    gates["duplicate_aliases_byte_identical"] = all(alias_bytes[a["line"]] == alias_bytes[a["retained_line"]] for a in scan["aliases"])

    reviews.sort(key=lambda r: r["locator"]["line"])
    meta_records = sorted(metadata_records.values(), key=lambda m: m["locator"]["line"])
    meta_ids_known = {m["source_id"] for m in meta_records}

    # Accounting identities and integrity gates.
    nonblank = acc["physical_lines"] - acc["blank"]
    parsed = nonblank - acc["parse_failure"]
    objects = parsed - acc["nonobject"]
    eligible_occ = objects - acc["hard_ineligible"]
    gates["record_accounting_balances"] = (
        eligible_occ == acc["exact_duplicate_occurrences"] + acc["eligible_unique"]
        and acc["eligible_unique"] == len(eligible)
    )
    gates["final_reviews_at_least_25000"] = len(reviews) >= TARGET_REVIEWS
    gates["review_rows_not_duplicated_by_join"] = len(reviews) == len(selected) == len({r["source_id"] for r in reviews})
    gates["no_source_id_collisions"] = len({r["source_id"] for r in reviews} | meta_ids_known) == len(reviews) + len(meta_records)
    gates["all_metadata_links_resolve"] = all(set(r["metadata_source_ids"]) <= meta_ids_known for r in reviews)
    gates["metadata_links_same_parent"] = all(
        metadata_records[r["raw"]["parent_asin"]]["raw"]["parent_asin"] == r["raw"]["parent_asin"] for r in reviews if r["metadata_source_ids"]
    )

    # Canonical files and membership lists.
    CORPUS_DIR.mkdir(parents=True, exist_ok=True)
    reviews_path, meta_path = CORPUS_DIR / "reviews.jsonl", CORPUS_DIR / "metadata.jsonl"
    write_lines(reviews_path, (dumps(r) for r in reviews))
    write_lines(meta_path, (dumps(m) for m in meta_records))
    write_lines(MANIFESTS / "selected_review_ids.txt", (r["source_id"] for r in reviews))
    write_lines(MANIFESTS / "selected_parent_ids.txt", selected_parents)
    write_lines(MANIFESTS / "reserve_review_ids.txt", (review_source_id(n) for _, _, n, _ in reserve))
    write_lines(MANIFESTS / "duplicate_aliases.jsonl", (dumps({**a, "retained_selected": a["retained_line"] in sel_by_line}) for a in scan["aliases"]))
    write_lines(MANIFESTS / "exclusions.jsonl", (dumps(e) for e in scan["exclusions"]))

    quality = quality_summary(reviews, meta_records, selected_parents, acc, meta_acc, gates, len(reserve), meta_conflicts)
    (MANIFESTS / "quality_summary.json").write_text(json.dumps(quality, indent=2, ensure_ascii=False) + "\n")

    frozen = all(gates.values())
    contract = {
        "policy_version": POLICY_VERSION,
        "dataset": {"name": "Amazon Reviews 2023", "category": CATEGORY, "attribution": "McAuley Lab, UC San Diego (Hou et al., 2024)"},
        "sources": {
            "reviews": {**raw_manifest["reviews"], "decompressed_stream_sha256": stream_sha, "physical_lines": acc["physical_lines"]},
            "metadata": {**raw_manifest["metadata"], "decompressed_stream_sha256": meta_sha, "physical_lines": meta_acc["physical_lines"]},
        },
        "policies": {
            "eligibility": "strict UTF-8 + JSON object (no duplicate keys, no NaN/Infinity); parent_asin non-empty without whitespace/control chars; norm-v1 title or text non-empty",
            "dedup": "exact bytes of the physical line without its terminal LF/CRLF; smallest line retained, others recorded as aliases",
            "sampling": {
                "unit": "review",
                "priority": "sha256(namespace LF category LF seed LF raw_fingerprint_hex LF), ascending; ties by raw fingerprint",
                "namespace": SAMPLING_NAMESPACE,
                "seed": SEED,
                "target": TARGET_REVIEWS,
                "reserve": RESERVE_REVIEWS,
                "per_product_cap": None,
                "quotas": None,
            },
            "metadata_join": "left lookup review.parent_asin = metadata.parent_asin; links as metadata_source_ids; no row duplication",
            "normalization": NORMALIZATION_VERSION,
            "exposure": EXPOSURE_VERSION,
            "source_ids": "review r{1-based physical line:06d} of the frozen review stream; metadata m-{parent_asin}",
            "serialization": "UTF-8, LF, one JSON object per line, keys sorted recursively, separators (',',':'), ensure_ascii=False, allow_nan=False; rows ordered by physical line",
        },
        "counts": {"reviews": len(reviews), "products": len(selected_parents), "metadata_records": len(meta_records), "reserve": len(reserve)},
        "files": {
            str(p.relative_to(ROOT)): sha256_file(p)
            for p in [reviews_path, meta_path] + [MANIFESTS / f for f in ("selected_review_ids.txt", "selected_parent_ids.txt", "reserve_review_ids.txt", "duplicate_aliases.jsonl", "exclusions.jsonl")]
        },
        "hard_gates": gates,
    }
    manifest = {
        "corpus_version": "corpus-v1",
        "frozen": frozen,
        "corpus_fingerprint": hashlib.sha256(dumps(contract).encode("utf-8")).hexdigest(),
        "fingerprint_input": "sha256 of the deterministic serialization of content_contract",
        "content_contract": contract,
    }
    (MANIFESTS / "corpus_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    build_record = {
        "built_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "runtime_seconds": round(time.time() - t0, 1),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "unicodedata_version": unicodedata.unidata_version,
        "corpus_fingerprint": manifest["corpus_fingerprint"],
    }
    (MANIFESTS / "build_record.json").write_text(json.dumps(build_record, indent=2) + "\n")
    if not frozen:
        failed = [k for k, v in gates.items() if not v]
        raise HardGateError(f"hard gates failed, corpus NOT frozen: {failed}")
    return manifest


def quality_summary(reviews, metas, parents, acc, meta_acc, gates, n_reserve, meta_conflicts) -> dict:
    per_parent = Counter(r["raw"]["parent_asin"] for r in reviews)
    depth = sorted(per_parent.values(), reverse=True)
    meta_by_id = {m["source_id"]: m for m in metas}
    matched_parents = {m["raw"]["parent_asin"] for m in metas}
    descriptive = lambda m: any(m["field_status"][k] == "present" for k in ("features", "description", "details"))
    words = [len(f"{r['normalized']['title']} {r['normalized']['text']}".split()) for r in reviews]
    dates = sorted(r["typed"]["review_date_utc"] for r in reviews if r["typed"]["review_date_utc"])
    norm_steps = Counter(s for r in reviews for f in ("title", "text") for s in r["normalization_steps"][f])
    mask_types = Counter(m["type"] for r in reviews for m in r["exposure"]["masks"])
    masked_ids = sorted(r["source_id"] for r in reviews if r["exposure"]["masks"])
    meta_mask_types = Counter(x["type"] for rec in metas for x in rec["exposure"]["masks"])
    status_counts = lambda recs, key: dict(Counter(r["field_status"][key] for r in recs))
    with_meta_and_3 = sum(1 for p, c in per_parent.items() if c >= 3 and p in matched_parents)
    return {
        "policy_version": POLICY_VERSION,
        "record_accounting_reviews": {
            **dict(acc),
            "nonblank": acc["physical_lines"] - acc["blank"],
            "initial_selected": len(reviews),
            "reserve": n_reserve,
            "pre_freeze_rejected": 0,
            "promoted_from_reserve": 0,
            "final_retained": len(reviews),
        },
        "record_accounting_metadata": dict(meta_acc),
        "hard_gates": gates,
        "coverage": {
            "review_level_metadata_match": {"numerator": sum(bool(r["metadata_source_ids"]) for r in reviews), "denominator": len(reviews)},
            "parent_level_metadata_match": {"numerator": len(matched_parents), "denominator": len(parents)},
            "parents_with_descriptive_metadata": {"numerator": sum(descriptive(m) for m in metas), "denominator": len(parents)},
            "metadata_conflict_parents": len(meta_conflicts),
            "variant_asin_available": {"numerator": sum(r["field_status"]["asin"] == "valid" for r in reviews), "denominator": len(reviews)},
        },
        "product_depth": {
            "parents": len(parents),
            "parents_with_2plus": sum(c >= 2 for c in depth),
            "parents_with_3plus": sum(c >= 3 for c in depth),
            "parents_with_5plus": sum(c >= 5 for c in depth),
            "parents_with_10plus": sum(c >= 10 for c in depth),
            "largest_parent_reviews": depth[0],
            "largest_parent_share": round(depth[0] / len(reviews), 4),
            "top10_parent_share": round(sum(depth[:10]) / len(reviews), 4),
            "review_targets": {
                "at_least_1000_parents": len(parents) >= 1000,
                "at_least_40_parents_with_metadata_and_3_reviews": with_meta_and_3 >= 40,
                "parents_with_metadata_and_3_reviews": with_meta_and_3,
            },
        },
        "review_field_status": {k: status_counts(reviews, k) for k in reviews[0]["field_status"]},
        "metadata_field_status": {k: status_counts(metas, k) for k in metas[0]["field_status"]},
        "review_distributions": {
            "rating": dict(sorted(Counter(r["typed"]["rating"] for r in reviews).items(), key=lambda kv: (kv[0] is None, kv[0]))),
            "review_date_min": dates[0] if dates else None,
            "review_date_max": dates[-1] if dates else None,
            "review_date_unknown": len(reviews) - len(dates),
            "year": dict(sorted(Counter(d[:4] for d in dates).items())),
            "verified_purchase_true": sum(r["typed"]["verified_purchase"] is True for r in reviews),
            "helpful_vote_positive": sum((r["typed"]["helpful_vote"] or 0) > 0 for r in reviews),
            "title_only": sum(r["field_status"]["text"] != "present" for r in reviews),
            "normalized_words": {"median": statistics.median(words), "p90": pct(words, 0.9), "p99": pct(words, 0.99), "max": max(words)},
        },
        "normalization_changes_review_fields": dict(norm_steps),
        "exposure_masking": {
            "review_masks_by_type": dict(mask_types),
            "reviews_with_masks": len(masked_ids),
            "masked_review_ids": masked_ids,
            "metadata_masks_by_type": dict(meta_mask_types),
            "metadata_records_with_masks": sum(bool(m["exposure"]["masks"]) for m in metas),
        },
        "metadata_records": len(meta_by_id),
    }


if __name__ == "__main__":
    try:
        m = build()
    except HardGateError as e:
        sys.exit(str(e))
    print(json.dumps({k: v for k, v in m.items() if k != "content_contract"} | {"counts": m["content_contract"]["counts"], "hard_gates": m["content_contract"]["hard_gates"]}, indent=2))
