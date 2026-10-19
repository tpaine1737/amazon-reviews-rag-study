"""Stage 7 development baseline: run, judgement sheets and scoring (stage7-baseline-protocol-v1).

Commands
  uv run python -m rag_assessment.baseline run [--execute]   # gated; without --execute only checks gates and prints the order
  uv run python -m rag_assessment.baseline sheets            # judgement sheets (correctness view masked) + judgments template
  uv run python -m rag_assessment.baseline score             # per-question scores, comparison and category tables

Gates for `run --execute`: frozen evaluation manifest (eval-v1), passing metric sanity results, and a
GEMINI_API_KEY. Only dev questions are ever loaded here; test questions are not opened.
"""

import csv
import hashlib
import json
import os
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from rag_assessment import scoring as S
from rag_assessment.config import ROOT, load_config

PROTOCOL = "stage7-baseline-protocol-v1"
EVAL = ROOT / "evaluation"
RUN_RAG, RUN_NR = ROOT / "runs/baseline_rag_dev", ROOT / "runs/baseline_no_retrieval_dev"
ANALYSIS = ROOT / "analysis"
CATEGORIES = ["metadata_lookup", "single_review_lookup", "review_plus_metadata", "multi_review_synthesis", "evidence_limits"]


def sha_json(obj) -> str:
    return hashlib.sha256(json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.open(encoding="utf-8")] if path.exists() else []


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


# --- gates and order ---------------------------------------------------------------------------

def gates(require_key: bool) -> tuple[dict, list[str]]:
    problems, info = [], {}
    manifest = EVAL / "evaluation_manifest.json"
    if not manifest.exists():
        problems.append("evaluation set is not frozen (evaluation/evaluation_manifest.json missing; blind review pending)")
    else:
        info["evaluation_manifest_sha256"] = hashlib.sha256(manifest.read_bytes()).hexdigest()
    sanity = EVAL / "metric_sanity_results.json"
    if not sanity.exists() or json.loads(sanity.read_text()).get("failures"):
        problems.append("metric sanity suite has not passed (run scripts/run_sanity_checks.py)")
    if require_key:
        from dotenv import load_dotenv
        load_dotenv(ROOT / ".env")
        if not os.environ.get("GEMINI_API_KEY"):
            problems.append("GEMINI_API_KEY missing")
    return info, problems


def pair_order(questions: list[dict], manifest_sha: str) -> list[tuple[dict, list[str]]]:
    """Five RAG->NR and five NR->RAG pairs: within each category the smaller pair-order hash goes RAG first."""
    first = {}
    by_cat = defaultdict(list)
    for q in questions:
        by_cat[q["category"]].append(q)
    for qs in by_cat.values():
        ranked = sorted(qs, key=lambda q: (sha_json(["stage7-dev-pair-order-v1", 42, manifest_sha, q["question_id"]]), q["question_id"]))
        for i, q in enumerate(ranked):
            first[q["question_id"]] = ["B", "NR"] if i % 2 == 0 else ["NR", "B"]
    ordered = sorted(questions, key=lambda q: (sha_json(["stage7-dev-question-order-v1", 42, manifest_sha, q["question_id"]]), q["question_id"]))
    return [(q, first[q["question_id"]]) for q in ordered]


# --- run ---------------------------------------------------------------------------------------

def run(execute: bool, questions: list[dict] | None = None, retriever=None, generator=None, out_rag: Path = RUN_RAG, out_nr: Path = RUN_NR, manifest_sha: str | None = None) -> dict:
    """Retrieval for every dev question, then paired generation in the frozen order.
    `questions/retriever/generator/out_*` are injectable for the mock self-test."""
    cfg = load_config()
    if questions is None:
        info, problems = gates(require_key=execute)
        if problems:
            return {"status": "blocked", "problems": problems}
        manifest_sha = info["evaluation_manifest_sha256"]
        questions = load_jsonl(EVAL / "questions_dev.jsonl")
    order = pair_order(questions, manifest_sha)
    if not execute:
        return {"status": "dry_run", "order": [(q["question_id"], q["category"], c) for q, c in order]}
    if retriever is None:
        from rag_assessment.retrieval import Retriever
        retriever = Retriever(cfg)
    if generator is None:
        from rag_assessment.generation import Generator
        generator = Generator(cfg, os.environ["GEMINI_API_KEY"])
    run_id = f"dev-baseline-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}"
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    packets = {}
    for q, _ in order:  # all retrieval traces before any generation call
        packets[q["question_id"]] = retriever.retrieve(q["question"])
    write_jsonl(out_rag / "retrieval.jsonl", [{"question_id": qid, "candidates": p["candidates"], "search": p["search"], "encoder_query": p["encoder_query"]} for qid, p in packets.items()])
    write_jsonl(out_rag / "contexts.jsonl", [{"question_id": qid, **{k: p[k] for k in ("selected_chunk_ids", "omitted", "segments", "citation_map", "context_text", "context_sha256", "token_count", "packet_version")}} for qid, p in packets.items()])
    responses = {"B": [], "NR": []}
    actual_order = []
    for q, conds in order:
        for cond in conds:
            rec = generator.generate(run_id=run_id, query_id=q["question_id"], condition=cond,
                                     prompt_version="RAG-P1" if cond == "B" else "NR-P1", question=q["question"],
                                     packet=packets[q["question_id"]] if cond == "B" else None, purpose="dev_baseline")
            rec["delivery"] = ("confirmed" if rec["provider_status"] == "completed" and rec.get("packet_context_sha256") == packets[q["question_id"]]["context_sha256"]
                               else ("delivery_unconfirmed" if cond == "B" else None))
            responses[cond].append(rec)
            actual_order.append([q["question_id"], cond, rec["provider_status"]])
    write_jsonl(out_rag / "responses.jsonl", responses["B"])
    write_jsonl(out_nr / "responses.jsonl", responses["NR"])
    manifest = {"protocol": PROTOCOL, "run_id": run_id, "started_utc": started, "finished_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "config_sha256": cfg["_meta"]["sha256"], "evaluation_manifest_sha256": manifest_sha, "generator": cfg["generation"],
                "planned_order": [(q["question_id"], c) for q, c in order], "actual_order": actual_order,
                "counts": {c: {"planned": len(questions), "provider_completed": sum(r["provider_status"] == "completed" for r in responses[c])} for c in responses}}
    for d in (out_rag, out_nr):
        (d / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return {"status": "completed", "run_id": run_id, "counts": manifest["counts"]}


# --- judgement sheets --------------------------------------------------------------------------

def response_status(rec: dict) -> str:
    if rec is None:
        return "not_run"
    if rec["provider_status"] != "completed":
        return {"transport_error": "provider_failure", "config_error": "provider_failure", "blocked": "provider_failure",
                "incomplete": "contract_unusable"}.get(rec["provider_status"], "provider_failure")
    v = rec["validation"]
    if v["validation_status"] in ("parse_error", "schema_error") or "missing_or_extra_fields" in v["flags"]:
        return "contract_unusable"
    return "usable"


def sheets(questions=None, run_rag=RUN_RAG, run_nr=RUN_NR, out=ANALYSIS / "judgment_sheets") -> dict:
    questions = questions or load_jsonl(EVAL / "questions_dev.jsonl")
    resp = {("B", r["query_id"]): r for r in load_jsonl(run_rag / "responses.jsonl")} | {("NR", r["query_id"]): r for r in load_jsonl(run_nr / "responses.jsonl")}
    ctx = {c["question_id"]: c for c in load_jsonl(run_rag / "contexts.jsonl")}
    out.mkdir(parents=True, exist_ok=True)
    template, correctness, grounding = [], [], []
    for q in questions:
        masked = []
        for cond in ("B", "NR"):
            r = resp.get((cond, q["question_id"]))
            st = response_status(r)
            parsed = (r or {}).get("validation", {}).get("parsed") or {}
            mask_id = "X" + hashlib.sha256(f"mask\n{q['question_id']}\n{cond}".encode()).hexdigest()[:6]
            text = f"{parsed.get('answer', '')}\nLIMITATION: {parsed.get('limitation', '')}"
            import re
            masked.append((mask_id, re.sub(r"\[S\d+(?:\s*,\s*S\d+)*\]", "[·]", text), st))
            template.append({"question_id": q["question_id"], "condition": cond, "mask_id": mask_id, "response_status": st,
                             "facts": {f["fact_id"]: None for f in q["required_facts"]},
                             "boundaries": {u["request_id"]: None for u in q["unresolved_requests"]},
                             "E": None, "U": None, "extra_claims": [], "claims": [] if cond == "B" else None,
                             "behavior": {"asserted_requested_fact_ids": [], "withheld_known_fact_ids": [], "boundary_compliant_request_ids": [],
                                          "asserted_unresolved_request_ids": [], "observed_answer_status": None, "status_mismatch": False},
                             "packet_sufficiency": None if cond == "B" else "not_applicable", "pending": ["answer"] + (["grounding"] if cond == "B" else []),
                             "judge": {"author": "Claude (claude-opus-5-5)", "rubric": S.RUBRIC_VERSION, "second_reviewer": None}})
        masked.sort()
        facts = "\n".join(f"  - {f['fact_id']}: {f['text']} (accept: {', '.join(f['acceptable_variants']) or '—'})" for f in q["required_facts"]) or "  (none)"
        unres = "\n".join(f"  - {u['request_id']}: {u['text']} — {u['expected_handling']}" for u in q["unresolved_requests"]) or "  (none)"
        correctness.append(f"## {q['question_id']}\nQ: {q['question']}\nExpected: {q['expected_answer']}\nFacts:\n{facts}\nUnresolved:\n{unres}\n" +
                           "\n".join(f"### {m} ({st})\n{t}\n" for m, t, st in masked))
        r = resp.get(("B", q["question_id"]))
        if r is not None and q["question_id"] in ctx:
            parsed = r.get("validation", {}).get("parsed") or {}
            grounding.append(f"## {q['question_id']}\nQ: {q['question']}\nPACKET:\n{ctx[q['question_id']]['context_text']}\n\nANSWER: {parsed.get('answer', '')}\nLIMITATION: {parsed.get('limitation', '')}\nCITATIONS: {parsed.get('citations')}\n")
    (out / "correctness_view.md").write_text("# Correctness view (conditions masked)\n\n" + "\n".join(correctness), encoding="utf-8")
    (out / "grounding_view.md").write_text("# Grounding view (RAG only)\n\n" + "\n".join(grounding), encoding="utf-8")
    tpl = run_rag.parent / "judgments_template.jsonl"
    write_jsonl(tpl, template)
    return {"sheets": str(out.relative_to(ROOT)) if out.is_relative_to(ROOT) else str(out), "template_rows": len(template)}


# --- scoring -----------------------------------------------------------------------------------

def score(questions=None, run_rag=RUN_RAG, run_nr=RUN_NR, judgments_path=None, analysis=ANALYSIS, vis=None) -> dict:
    questions = questions or load_jsonl(EVAL / "questions_dev.jsonl")
    judgments_path = judgments_path or run_rag.parent / "judgments.jsonl"
    vis = vis or S.Visibility()
    resp = {("B", r["query_id"]): r for r in load_jsonl(run_rag / "responses.jsonl")} | {("NR", r["query_id"]): r for r in load_jsonl(run_nr / "responses.jsonl")}
    ctx = {c["question_id"]: c for c in load_jsonl(run_rag / "contexts.jsonl")}
    ret = {r["question_id"]: r for r in load_jsonl(run_rag / "retrieval.jsonl")}
    judg = {(j["condition"], j["question_id"]): j for j in load_jsonl(judgments_path)}
    rows = []
    for q in questions:
        gold = vis.gold_in_exposure(q)
        for cond in ("B", "NR"):
            r = resp.get((cond, q["question_id"]))
            j = judg.get((cond, q["question_id"])) or {"response_status": response_status(r), "pending": ["answer", "grounding"]}
            j.setdefault("response_status", response_status(r))
            row = {"question_id": q["question_id"], "condition": cond, "category": q["category"], "answerability": q["answerability"],
                   "response_status": j["response_status"], "scorer": S.SCORER_VERSION, "spec": S.SPEC_VERSION}
            if cond == "B":
                c = ctx.get(q["question_id"])
                top5 = [x["chunk_id"] for x in ret[q["question_id"]]["candidates"][:5]] if q["question_id"] in ret else None
                row.update(S.retrieval_scores(gold, vis.from_groups(top5) if top5 else None,
                                              vis.from_packet(c) if c else None, (r or {}).get("delivery")))
            else:
                row.update({k: S.na("no_retrieval_condition") for k in ("H", "C", "D")})
            row.update(S.answer_scores(q, j))
            parsed = ((r or {}).get("validation") or {}).get("parsed") or {}
            labels = ((r or {}).get("validation") or {}).get("inline_labels", []) + list(parsed.get("citations") or [])
            valid = set(ctx[q["question_id"]]["citation_map"]) if cond == "B" and q["question_id"] in ctx else set()
            row.update(S.grounding_scores(j, cond == "B", labels, valid))
            row["behavior"] = S.behaviour_events(q, j, cond == "B")
            row["flags"] = ((r or {}).get("validation") or {}).get("flags", [])
            rows.append(row)
    analysis.mkdir(parents=True, exist_ok=True)
    write_jsonl(run_rag.parent / "per_question_scores.jsonl", rows)
    n = len(questions)
    elig = {"H": sum(bool(q["required_evidence_sets"]) for q in questions), "A": n, "G": n}
    summary = {"protocol": PROTOCOL, "scorer": S.SCORER_VERSION, "conditions": {}}
    for cond in ("B", "NR"):
        rs = [r for r in rows if r["condition"] == cond]
        s = {m: S.macro(rs, m, elig.get(m, n)) for m in (["H", "C", "D", "A", "G", "V", "CC", "CP"] if cond == "B" else ["A"])}
        s["status_counts"] = {st: sum(r["response_status"] == st for r in rs) for st in ("usable", "provider_failure", "timeout", "contract_unusable", "not_run")}
        s["behavior"] = {k: S.rate([r["behavior"][k] for r in rs], sum(1 for q in questions if (k != "CAR" or q["answerability"] == "insufficient") and (k not in ("FA_corpus", "FA_context") or q["required_facts"]) and (k != "UAR" or q["unresolved_requests"])))
                         for k in ("CAR", "FA_corpus", "UAR") + (("FA_context",) if cond == "B" else ())}
        s["A_pending_bound"] = S.pending_bound([r["A"]["value"] for r in rs])
        s["categories"] = {c: S.macro([r for r in rs if r["category"] == c], "A", sum(q["category"] == c for q in questions)) for c in CATEGORIES}
        summary["conditions"][cond] = s
    a = {cond: {r["question_id"]: r["A"]["value"] for r in rows if r["condition"] == cond} for cond in ("B", "NR")}
    summary["paired_A"] = S.paired(a["B"], a["NR"])
    (analysis / "development_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    with (analysis / "development_comparison.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["question_id", "category", "answerability", "A_RAG", "A_NR", "delta", "H", "C", "D", "G", "status_RAG", "status_NR"])
        for q in questions:
            b = next(r for r in rows if r["question_id"] == q["question_id"] and r["condition"] == "B")
            nr = next(r for r in rows if r["question_id"] == q["question_id"] and r["condition"] == "NR")
            d = summary["paired_A"]["deltas"].get(q["question_id"])
            w.writerow([q["question_id"], q["category"], q["answerability"], b["A"]["value"], nr["A"]["value"], d,
                        b["H"]["value"], b["C"]["value"], b["D"]["value"], b["G"]["value"], b["response_status"], nr["response_status"]])
    with (analysis / "category_breakdown.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["category", "condition", "mean_A", "n_scored", "n_eligible"])
        for cond in ("B", "NR"):
            for c, m in summary["conditions"][cond]["categories"].items():
                w.writerow([c, cond, m["mean"], m["n_scored"], m["n_eligible"]])
    return summary


def review(path: Path, judgments_path: Path = RUN_RAG.parent / "judgments.jsonl") -> dict:
    """Apply the exported second-review page results (scripts/make_second_review.py) to judgments.jsonl.
    Agreed rows are marked reviewed; disagreements are listed for resolution against the sources."""
    res = json.loads(Path(path).read_text())
    version = hashlib.sha256(judgments_path.read_bytes()).hexdigest()[:12]
    if res["judgments_version"] != version:
        raise SystemExit(f"review was made on judgments {res['judgments_version']}, current file is {version}; regenerate the page")
    (judgments_path.parent / "second_review_results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n")
    by = {(r["question_id"], r["condition"]): r for r in res["results"]}
    rows, disputed, missing = load_jsonl(judgments_path), [], []
    for j in rows:
        if not j["judge"].get("second_review_required"):
            continue
        r = by.get((j["question_id"], j["condition"])) or {}
        if not r and j["judge"].get("review_outcome"):
            continue  # already reviewed (e.g. a variant row copied from a reviewed B row)
        if r.get("decision") not in ("agree", "disagree"):
            missing.append([j["question_id"], j["condition"]])
            continue
        j["judge"].update(second_reviewer=res.get("reviewer") or "user", review_outcome="agreed" if r["decision"] == "agree" else "disputed",
                          review_note=r.get("note", ""), reviewed_at=r.get("decided_at"))
        if r["decision"] == "disagree":
            disputed.append({"question_id": j["question_id"], "condition": j["condition"], "note": r.get("note", "")})
    write_jsonl(judgments_path, rows)
    return {"reviewed": sum(1 for j in rows if j["judge"].get("review_outcome")), "disputed": disputed, "missing": missing}


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "run":
        print(json.dumps(run(execute="--execute" in sys.argv), indent=1))
    elif cmd == "sheets":
        print(json.dumps(sheets(), indent=1))
    elif cmd == "score":
        print(json.dumps(score(), indent=1, default=str))
    elif cmd == "review":
        print(json.dumps(review(Path(sys.argv[2]), *([Path(sys.argv[3])] if len(sys.argv) > 3 else [])), indent=1))
