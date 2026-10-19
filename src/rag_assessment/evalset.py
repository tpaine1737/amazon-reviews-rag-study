"""Evaluation set tooling (eval-guidelines-v1): split, candidate queue, dossiers, build, validate.

Commands
  uv run python -m rag_assessment.evalset plan            # split + slot reservations -> evaluation/split_plan.json
  uv run python -m rag_assessment.evalset dossier ASIN..  # print every canonical source of products
  uv run python -m rag_assessment.evalset build           # evaluation/drafts.json -> canonical files + validation

Candidate selection uses source properties only (no retrieval or model output).
"""

import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from rag_assessment.config import ROOT, load_config

EVAL = ROOT / "evaluation"
SPLIT_NS, ORDER_NS, SEED = "stage5-product-split-v1", "stage5-candidate-order-v1", "42"
SLOTS = {  # fixed fill order: C -> F -> D -> B -> A, dev before test
    "dev": [("review_plus_metadata", 2), ("evidence_limits:insufficient", 1), ("evidence_limits:partial", 1),
            ("multi_review_synthesis", 2), ("single_review_lookup", 2), ("metadata_lookup", 2)],
    "test": [("review_plus_metadata", 6), ("evidence_limits:insufficient", 3), ("evidence_limits:partial", 1),
             ("multi_review_synthesis", 4), ("single_review_lookup", 3), ("metadata_lookup", 3)],
}
CATEGORIES = ["metadata_lookup", "single_review_lookup", "review_plus_metadata", "multi_review_synthesis", "evidence_limits"]
MAX_SCOPE_REVIEWS, MAX_SCOPE_WORDS, SUBSTANTIVE_WORDS = 20, 1000, 15


def _h(ns: str, fp: str, parent: str) -> str:
    return hashlib.sha256(f"{ns}\n{SEED}\n{fp}\n{parent}\n".encode("utf-8")).hexdigest()


def split_of(fp: str, parent: str) -> str:
    return "dev" if int(_h(SPLIT_NS, fp, parent), 16) % 3 == 0 else "test"


def load_corpus():
    reviews = defaultdict(list)
    for line in (ROOT / "data/corpus/reviews.jsonl").open(encoding="utf-8"):
        r = json.loads(line)
        reviews[r["raw"]["parent_asin"]].append(r)
    metas = {}
    for line in (ROOT / "data/corpus/metadata.jsonl").open(encoding="utf-8"):
        m = json.loads(line)
        metas[m["raw"]["parent_asin"]] = m
    return reviews, metas


def _words(s: str) -> int:
    return len(s.split())


def meta_texts(m: dict) -> list[tuple[str, str]]:
    n = m["normalized"]
    out = [("title", n.get("title", ""))]
    out += [(f"features[{i}]", f) for i, f in enumerate(n.get("features") or []) if isinstance(f, str)]
    out += [(f"description[{i}]", d) for i, d in enumerate(n.get("description") or []) if isinstance(d, str)]
    out += [(f"details.{k}", v) for k, v in sorted((n.get("details") or {}).items()) if isinstance(v, str)]
    return [(p, t) for p, t in out if t]


def eligibility(reviews: list[dict], m: dict) -> set[str]:
    """Source-only eligibility per slot type (guidelines: split and candidates)."""
    substantive = [r for r in reviews if _words(r["normalized"]["text"]) >= SUBSTANTIVE_WORDS]
    scope_words = sum(_words(r["normalized"]["title"]) + _words(r["normalized"]["text"]) for r in reviews) + sum(_words(t) for _, t in meta_texts(m))
    small = len(reviews) <= MAX_SCOPE_REVIEWS and scope_words <= MAX_SCOPE_WORDS
    rich_meta = m["field_status"]["features"] == "present" or m["field_status"]["description"] == "present"
    has_title = m["field_status"]["title"] == "present"
    out = set()
    if rich_meta:
        out.add("metadata_lookup")
    if substantive:
        out.add("single_review_lookup")
    if rich_meta and substantive and small:
        out.add("review_plus_metadata")
    if len(substantive) >= 2 and small:
        out.add("multi_review_synthesis")
    if small and has_title and reviews:
        out.add("evidence_limits:insufficient")
        if substantive or rich_meta:
            out.add("evidence_limits:partial")
    return out


def plan() -> dict:
    fp = load_config()["corpus"]["fingerprint"]
    reviews, metas = load_corpus()
    pools = defaultdict(list)
    for parent in metas:
        pools[split_of(fp, parent)].append(parent)
    elig = {p: eligibility(reviews[p], metas[p]) for p in metas}
    out = {"seed": SEED, "split_namespace": SPLIT_NS, "order_namespace": ORDER_NS, "corpus_fingerprint": fp,
           "pool_sizes": {s: len(v) for s, v in pools.items()}, "slots": []}
    for split, slots in SLOTS.items():
        order = sorted(pools[split], key=lambda p: (_h(ORDER_NS, fp, p), p))
        used: set[str] = set()
        reserved = []
        for slot_type, n in slots:
            for k in range(n):
                pick = next(p for p in order if p not in used and slot_type in elig[p])
                used.add(pick)
                reserved.append((slot_type, k + 1, pick))
        for slot_type, k, pick in reserved:  # backups exclude every primary of the split
            backups = [p for p in order if p not in used and slot_type in elig[p]][:8]
            out["slots"].append({"slot": f"{split}-{slot_type}-{k}", "split": split, "slot_type": slot_type,
                                 "primary": pick, "backups": backups})
        cap = Counter(t for p in pools[split] if p not in used for t in elig[p])
        out.setdefault("remaining_capacity", {})[split] = dict(cap)
    (EVAL / "split_plan.json").write_text(json.dumps(out, indent=2) + "\n")
    return out


def dossier(parent: str, reviews=None, metas=None) -> str:
    if reviews is None:
        reviews, metas = load_corpus()
    m = metas[parent]
    lines = [f"### PRODUCT {parent}  ({len(reviews[parent])} review(s) in corpus)", f"[{m['source_id']}] METADATA"]
    for path, text in meta_texts(m):
        lines.append(f"  {path}: {text}")
    t = m["typed"]
    lines.append(f"  typed.price_usd_at_crawl: {t['price_usd_at_crawl']} | typed.average_rating: {t['average_rating']} | typed.rating_number: {t['rating_number']} | store: {m['normalized'].get('store')}")
    for r in sorted(reviews[parent], key=lambda r: r["source_id"]):
        ty = r["typed"]
        lines.append(f"[{r['source_id']}] REVIEW rating={ty['rating']} date={ty['review_date_utc']} verified={ty['verified_purchase']} asin={r['raw']['asin']}")
        lines.append(f"  title: {r['normalized']['title']}")
        lines.append(f"  text: {r['normalized']['text']}")
    return "\n".join(lines)


# --- build and validate ------------------------------------------------------------------------

GUIDELINE_VERSION = "eval-guidelines-v1"
EXPECTED_ANSWERABILITY = {"dev": {"answerable": 8, "partial": 1, "insufficient": 1}, "test": {"answerable": 16, "partial": 1, "insufficient": 3}}
EXPECTED_CATEGORY = {"dev": {"metadata_lookup": 2, "single_review_lookup": 2, "review_plus_metadata": 2, "multi_review_synthesis": 2, "evidence_limits": 2},
                     "test": {"metadata_lookup": 3, "single_review_lookup": 3, "review_plus_metadata": 6, "multi_review_synthesis": 4, "evidence_limits": 4}}
BEHAVIOR = {"answerable": "answer", "partial": "partial", "insufficient": "abstain"}


def question_id(parent: str) -> str:
    return "q-" + hashlib.sha256(f"stage5-question-id-v1\n{parent}".encode()).hexdigest()[:8]


def field_value(rec: dict, path: str):
    """Resolve a gold field path on a canonical record (normalised text or typed scalar)."""
    if path.startswith("typed."):
        return rec["typed"][path[len("typed."):]]
    node = rec["normalized"]
    if path.startswith("details."):
        return node["details"][path[len("details."):]]
    if "[" in path:
        name, idx = path[:-1].split("[")
        return node[name][int(idx)]
    return node[path]


def build() -> dict:
    fp = load_config()["corpus"]["fingerprint"]
    reviews, metas = load_corpus()
    by_id = {r["source_id"]: r for rs in reviews.values() for r in rs} | {m["source_id"]: m for m in metas.values()}
    plan_ = json.loads((EVAL / "split_plan.json").read_text())
    slots = {s["slot"]: s for s in plan_["slots"]}
    drafts = json.loads((EVAL / "drafts.json").read_text())
    errors, records = [], []
    revisions = EVAL / "review_revisions.jsonl"
    if revisions.exists():  # blind-review revisions, applied on top of the committed draft
        by_qid = {question_id(d["parent_asin"]): d for d in drafts}
        for rv in map(json.loads, revisions.open(encoding="utf-8")):
            ev = next(e for e in by_qid[rv["question_id"]]["evidence"] if e["evidence_id"] == rv["evidence_id"])
            if any(ev[k] != v for k, v in rv["before"].items()):
                errors.append(f"{rv['question_id']} {rv['evidence_id']}: draft does not match the revision's 'before'")
            ev.update(rv["after"])

    for d in drafts:
        qid, parent, slot = question_id(d["parent_asin"]), d["parent_asin"], slots[d["slot"]]
        err = lambda msg: errors.append(f"{d['slot']} ({qid}): {msg}")
        if parent != slot["primary"] and parent not in slot["backups"]:
            err("product is not the slot's reserved candidate or a listed backup")
        split = slot["split"]
        if split_of(fp, parent) != split:
            err("product hashes to the other split")
        spans = []
        for ev in d["evidence"]:
            src = by_id.get(ev["source_id"])
            if src is None:
                err(f"unknown source {ev['source_id']}")
                continue
            if src["raw"]["parent_asin"] != parent:
                err(f"{ev['source_id']} belongs to another product")
            value = field_value(src, ev["field_path"])
            if ev["field_path"].startswith("typed."):
                start = end = None
                if str(value) != ev["quote"]:
                    err(f"{ev['evidence_id']}: typed value {value!r} != quote")
            else:
                start = value.find(ev["quote"])
                if start < 0:
                    err(f"{ev['evidence_id']}: quote not found in {ev['source_id']} {ev['field_path']}")
                end = start + len(ev["quote"]) if start >= 0 else None
            role = ev.get("role", "gold_support")
            spans.append({"evidence_id": ev["evidence_id"], "source_id": ev["source_id"], "source_type": src["source_type"],
                          "field_path": ev["field_path"], "start": start, "end": end, "quote": ev["quote"],
                          "supports_fact_ids": ev["supports_fact_ids"], "role": role,
                          "relevance_grade": ev.get("relevance_grade", 2 if ev["supports_fact_ids"] else 1)})
        facts = {f["fact_id"] for f in d["required_facts"]}
        span_by = {s["evidence_id"]: s for s in spans}
        ans, unresolved = d["answerability"], d.get("unresolved_requests", [])
        sets = d["required_evidence_sets"]
        if ans == "answerable" and (not facts or not sets or unresolved):
            err("answerable needs facts and sets and no unresolved requests")
        if ans == "partial" and (not facts or not sets or not unresolved or "scope_audit" not in d.get("checks", {})):
            err("partial needs facts, sets, unresolved requests and a scope audit")
        if ans == "insufficient" and (facts or sets or not unresolved or "scope_audit" not in d.get("checks", {})):
            err("insufficient needs no facts/sets, unresolved requests and a scope audit")
        for s in spans:
            if s["role"] == "gold_support" and (not s["supports_fact_ids"] or set(s["supports_fact_ids"]) - facts):
                err(f"{s['evidence_id']}: gold_support must link existing facts")
        for alt in sets:
            members = [span_by[e] for e in alt if e in span_by]
            if len(members) != len(alt):
                err(f"set {alt} references unknown evidence")
            covered = {f for m in members for f in m["supports_fact_ids"]}
            if not facts <= covered:
                err(f"set {alt} does not cover facts {sorted(facts - covered)}")
            types = {m["source_type"] for m in members}
            review_sources = {m["source_id"] for m in members if m["source_type"] == "review"}
            cat = d["category"]
            if cat == "review_plus_metadata" and types != {"review", "metadata"}:
                err(f"joint set {alt} must contain review and metadata evidence")
            if cat == "multi_review_synthesis" and len(review_sources) < 2:
                err(f"synthesis set {alt} needs two distinct reviews")
            if cat == "single_review_lookup" and types != {"review"}:
                err(f"single-review set {alt} must be review evidence")
            if cat == "metadata_lookup" and types != {"metadata"}:
                err(f"metadata set {alt} must be metadata evidence")
        checks = d.get("checks", {})
        if d["category"] == "review_plus_metadata":
            jn = checks.get("joint_necessity", {})
            if not jn.get("metadata_only_missing_fact_ids") or not jn.get("review_only_missing_fact_ids"):
                err("joint necessity check incomplete")
        if "scope_audit" in checks:
            expected_sources = {metas[parent]["source_id"]} | {r["source_id"] for r in reviews[parent]}
            if set(checks["scope_audit"]["sources"]) != expected_sources:
                err("scope audit does not list every source of the product")
        asins = sorted({by_id[s["source_id"]]["raw"]["asin"] for s in spans if s["source_type"] == "review"} - {parent})
        records.append({
            "question_id": qid, "record_revision": 1, "split": split, "category": d["category"], "tags": d.get("tags", []),
            "question": d["question"],
            "scope": {"corpus_ref": f"corpus-v1:{fp}", "group_id": parent, "parent_asins": [parent], "asins": asins},
            "answerability": ans, "expected_answer": d["expected_answer"], "expected_behavior": BEHAVIOR[ans],
            "required_facts": d["required_facts"], "unresolved_requests": unresolved,
            "required_evidence_sets": sets, "evidence_spans": spans, "checks": checks,
            "forbidden_inferences": d.get("forbidden_inferences", []),
            "annotation": {"status": "drafted", "creation_method": "ai_draft_evidence_first", "annotator": "Claude (claude-opus-5-5)",
                           "reviewer": None, "review_mode": None, "guideline_version": GUIDELINE_VERSION, "slot": d["slot"],
                           "ai_assistance": {"role": "draft_generation", "model": "claude-opus-5-5", "inputs": "canonical corpus records of the product only"}},
            "is_synthetic": False,
        })

    # Set-level gates.
    for split in ("dev", "test"):
        rs = [r for r in records if r["split"] == split]
        if Counter(r["category"] for r in rs) != Counter(EXPECTED_CATEGORY[split]):
            errors.append(f"{split}: category counts {dict(Counter(r['category'] for r in rs))}")
        if Counter(r["answerability"] for r in rs) != Counter(EXPECTED_ANSWERABILITY[split]):
            errors.append(f"{split}: answerability counts {dict(Counter(r['answerability'] for r in rs))}")
    if len({r["scope"]["group_id"] for r in records}) != len(records):
        errors.append("a product is used by more than one question")
    if len({r["question"].strip().lower() for r in records}) != len(records):
        errors.append("duplicate question text")
    if len({r["question_id"] for r in records}) != len(records):
        errors.append("question_id collision")

    records.sort(key=lambda r: (r["split"], r["question_id"]))
    write = lambda name, rows: (EVAL / name).write_text("".join(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n" for x in rows))
    write("questions.jsonl", records)
    write("questions_dev.jsonl", [r for r in records if r["split"] == "dev"])
    write("questions_test.jsonl", [r for r in records if r["split"] == "test"])
    write("evidence_annotations.jsonl", [{"question_id": r["question_id"], "split": r["split"], **s} for r in records for s in r["evidence_spans"]])
    write("source_scopes.jsonl", [{"question_id": r["question_id"], "split": r["split"], "category": r["category"], **r["checks"]} for r in records if r["checks"]])
    log = [{"slot": s["slot"], "candidate": s["primary"], "decision": "accepted_at_prescreen",
            "reason": "source dossier supports the slot's evidence requirement"} for s in plan_["slots"]]
    write("candidate_log.jsonl", log)
    qa = {"guideline_version": GUIDELINE_VERSION, "stage": "drafted_awaiting_blind_review", "questions": len(records),
          "by_split_category": {s: dict(Counter(r["category"] for r in records if r["split"] == s)) for s in ("dev", "test")},
          "by_split_answerability": {s: dict(Counter(r["answerability"] for r in records if r["split"] == s)) for s in ("dev", "test")},
          "automatic_checks_passed": not errors, "errors": errors, "extra_candidates_used": 0,
          "human_review": "pending"}
    notes = EVAL / "blinding_notes.json"
    if notes.exists():
        qa["blinding_limitations"] = json.loads(notes.read_text())
    (EVAL / "qa_report.json").write_text(json.dumps(qa, indent=2) + "\n")
    return qa


def ingest_review(path: Path) -> dict:
    """Apply the exported blind-review results; freeze v1 only if every question ends accepted.

    The export is kept verbatim in blind_review_results.json. A "revise" decision is resolved by a
    structured entry in review_revisions.jsonl (the reviewer's note transcribed as before/after
    evidence); build() applies it on top of drafts.json and re-runs every automatic check. When the
    reviewer's own account differs from the export metadata, review_attestation.json records it and
    the export values are kept alongside.
    """
    review = json.loads(Path(path).read_text())
    qfile = EVAL / "questions.jsonl"
    version = hashlib.sha256(qfile.read_bytes()).hexdigest()[:12]
    if review["questions_version"] != version:
        raise SystemExit(f"review was made on questions {review['questions_version']}, current file is {version}; regenerate the page")
    results = {r["question_id"]: r for r in review["results"]}
    rev_file, att_file = EVAL / "review_revisions.jsonl", EVAL / "review_attestation.json"
    revisions = [json.loads(line) for line in rev_file.open(encoding="utf-8")] if rev_file.exists() else []
    attestation = json.loads(att_file.read_text()) if att_file.exists() else {}
    revised = {rv["question_id"] for rv in revisions}
    if revisions:
        for qid in revised:
            if results.get(qid, {}).get("decision") != "revise":
                raise SystemExit(f"{qid}: revision given but the review decision is not 'revise'")
        rebuilt = build()  # applies review_revisions.jsonl on top of drafts.json
        if not rebuilt["automatic_checks_passed"]:
            raise SystemExit(f"automatic checks fail after revisions: {rebuilt['errors']}")
    (EVAL / "blind_review_results.json").write_text(json.dumps(review, indent=2, ensure_ascii=False) + "\n")
    records = [json.loads(line) for line in qfile.open(encoding="utf-8")]
    agree, pending = [], []
    for rec in records:
        r = results.get(rec["question_id"], {})
        first = (r.get("first") or {}).get("answerability")
        agree.append(first == rec["answerability"])
        rec["annotation"].update({"reviewer": attestation.get("reviewer") or review.get("reviewer") or "user",
                                  "review_mode": attestation.get("review_mode") or review["review_mode"],
                                  "blind_first_pass": r.get("first"), "review_decision": r.get("decision") or None,
                                  "review_note": r.get("note") or "", "revealed_at": r.get("revealed_at"), "decided_at": r.get("decided_at")})
        if attestation.get("assistance"):
            rec["annotation"]["review_assistance"] = attestation["assistance"]
        if rec["question_id"] in revised:
            rec["record_revision"] += 1
        if r.get("revealed") and (r.get("decision") == "accept" or (r.get("decision") == "revise" and rec["question_id"] in revised)):
            rec["annotation"]["status"] = "source_verified"
        else:
            pending.append({"question_id": rec["question_id"], "slot": rec["annotation"]["slot"], "decision": r.get("decision"), "note": r.get("note", "")})
    qa = json.loads((EVAL / "qa_report.json").read_text())
    qa["human_review"] = {"reviewer": attestation.get("reviewer") or review.get("reviewer"),
                          "mode": attestation.get("review_mode") or review["review_mode"], "exported_at": review["exported_at"],
                          "blind_answerability_agreement": f"{sum(agree)}/{len(agree)}",
                          "decisions": dict(Counter((results.get(r["question_id"], {}).get("decision") or "missing") for r in records)),
                          "revisions_applied": sorted(revised), "pending": pending}
    if attestation:
        qa["human_review"].update(assistance=attestation.get("assistance"),
                                  export_metadata={k: review.get(k) for k in ("reviewer", "review_mode", "review_process") if k in review})
    frozen = not pending and qa["automatic_checks_passed"]
    qa["stage"] = "frozen_v1" if frozen else "reviewed_with_open_items"
    (EVAL / "qa_report.json").write_text(json.dumps(qa, indent=2) + "\n")
    write = lambda name, rows: (EVAL / name).write_text("".join(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n" for x in rows))
    write("questions.jsonl", records)
    write("questions_dev.jsonl", [r for r in records if r["split"] == "dev"])
    write("questions_test.jsonl", [r for r in records if r["split"] == "test"])
    if frozen:
        files = ["questions.jsonl", "questions_dev.jsonl", "questions_test.jsonl", "evidence_annotations.jsonl", "source_scopes.jsonl",
                 "split_plan.json", "candidate_log.jsonl", "annotation_guidelines.md", "qa_report.json", "blind_review_results.json"]
        (EVAL / "annotation_changes.jsonl").touch()
        files += ["annotation_changes.jsonl", "drafts.json"] + [f.name for f in (rev_file, att_file) if f.exists()]
        from datetime import datetime, timezone
        manifest = {"evaluation_version": "eval-v1", "frozen_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "corpus_fingerprint": load_config()["corpus"]["fingerprint"], "guideline_version": GUIDELINE_VERSION,
                    "counts": qa["by_split_category"], "answerability": qa["by_split_answerability"],
                    "annotation": {"drafting": "Claude (claude-opus-5-5), evidence-first", "second_pass": qa["human_review"]["mode"], "reviewer": qa["human_review"]["reviewer"],
                                   "second_pass_assistance": qa["human_review"].get("assistance")},
                    "files": {f"evaluation/{f}": hashlib.sha256((EVAL / f).read_bytes()).hexdigest() for f in files}}
        (EVAL / "evaluation_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return qa


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "plan"
    if cmd == "ingest":
        print(json.dumps(ingest_review(Path(sys.argv[2])), indent=1))
        sys.exit(0)
    if cmd == "build":
        print(json.dumps(build(), indent=1))
        sys.exit(0)
    if cmd == "plan":
        p = plan()
        print(json.dumps({"pool_sizes": p["pool_sizes"], "slots": [(s["slot"], s["primary"]) for s in p["slots"]], "remaining_capacity": p["remaining_capacity"]}, indent=1))
    elif cmd == "dossier":
        rv, mt = load_corpus()
        for a in sys.argv[2:]:
            print(dossier(a, rv, mt), "\n")
