"""Stage 8 experiments: one RAG variant on the dev set against the frozen baseline B.

E1 = B with the product-coherent top-5 selection (configs/e1_product_coherent.toml), pre-registered
in analysis/stage8_hypotheses_e1_preregistration.md before this code existed. E2 = B with
distractor removal (configs/e2_distractor_removal.toml), registered there after E1. Only the RAG
condition is run; NR does not depend on retrieval. A request identical to one B already sent (same
prompt, packet text and decoding) is answered from the exact-match cache and recorded as reused,
not as a new sample.

    uv run python -m rag_assessment.experiments run E1            # gates + planned order
    uv run python -m rag_assessment.experiments run E1 --execute  # retrieval, then 10 generation calls
    uv run python -m rag_assessment.experiments sheets E1         # judgement views for changed rows + template
    uv run python -m rag_assessment.experiments score E1          # per-question scores and the paired comparison with B
"""

import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone

from rag_assessment import baseline as BL
from rag_assessment import scoring as S
from rag_assessment.config import ROOT, load_config

VARIANTS = {
    "E1": {"config": ROOT / "configs/e1_product_coherent.toml", "out": ROOT / "runs/e1_product_coherent_dev",
           "purpose": "e1_dev", "preregistration": "analysis/stage8_hypotheses_e1_preregistration.md"},
    "E2": {"config": ROOT / "configs/e2_distractor_removal.toml", "out": ROOT / "runs/e2_distractor_removal_dev",
           "purpose": "e2_dev", "preregistration": "analysis/stage8_hypotheses_e1_preregistration.md#experiment-2-registration"},
}


def _git_head() -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return None


def run(name: str, execute: bool) -> dict:
    v = VARIANTS[name]
    cfg = load_config(v["config"])
    info, problems = BL.gates(require_key=execute)
    if problems:
        return {"status": "blocked", "problems": problems}
    questions = BL.load_jsonl(BL.EVAL / "questions_dev.jsonl")
    order = [q for q, _ in BL.pair_order(questions, info["evaluation_manifest_sha256"])]  # same question order as B
    if not execute:
        return {"status": "dry_run", "variant": name, "config_sha256": cfg["_meta"]["sha256"], "order": [q["question_id"] for q in order]}
    from rag_assessment.generation import Generator
    from rag_assessment.retrieval import Retriever
    retriever, generator = Retriever(cfg), Generator(cfg, os.environ["GEMINI_API_KEY"])
    out = v["out"]
    run_id = f"{name.lower()}-dev-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}"
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    packets = {q["question_id"]: retriever.retrieve(q["question"]) for q in order}  # all retrieval before any call
    BL.write_jsonl(out / "retrieval.jsonl", [{"question_id": qid, "candidates": p["candidates"], "search": p["search"], "encoder_query": p["encoder_query"],
                                              "selection": p["selection"]} for qid, p in packets.items()])
    BL.write_jsonl(out / "contexts.jsonl", [{"question_id": qid, **{k: p[k] for k in ("selection", "selected_chunk_ids", "omitted", "segments", "citation_map",
                                                                                     "context_text", "context_sha256", "token_count", "packet_version")}}
                                            for qid, p in packets.items()])
    responses = []
    for q in order:
        p = packets[q["question_id"]]
        rec = generator.generate(run_id=run_id, query_id=q["question_id"], condition=name, prompt_version="RAG-P1",
                                 question=q["question"], packet=p, purpose=v["purpose"])
        rec["delivery"] = "confirmed" if rec["provider_status"] == "completed" and rec.get("packet_context_sha256") == p["context_sha256"] else "delivery_unconfirmed"
        responses.append(rec)
    BL.write_jsonl(out / "responses.jsonl", responses)
    b_manifest = json.loads((BL.RUN_RAG / "run_manifest.json").read_text())
    manifest = {"variant": name, "run_id": run_id, "started_utc": started, "finished_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "config": cfg["_meta"], "selection_rule": cfg["retrieval"].get("selection"), "preregistration": v["preregistration"],
                "code_commit": _git_head(),
                "code_sha256": {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest() for f in
                                ("src/rag_assessment/retrieval.py", "src/rag_assessment/experiments.py", "src/rag_assessment/generation.py")},
                "baseline_run_id": b_manifest["run_id"], "evaluation_manifest_sha256": info["evaluation_manifest_sha256"],
                "generator": cfg["generation"], "order": [q["question_id"] for q in order],
                "counts": {"planned": len(order), "provider_completed": sum(r["provider_status"] == "completed" for r in responses),
                           "cache_reused": sum(bool(r.get("cache_hit")) for r in responses),
                           "physical_calls": sum(len(r["attempts"]) for r in responses if not r.get("cache_hit"))}}
    (out / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return {"status": "completed", "run_id": run_id, "counts": manifest["counts"]}


def _load(name: str):
    out = VARIANTS[name]["out"]
    resp = {r["query_id"]: r for r in BL.load_jsonl(out / "responses.jsonl")}
    ctx = {c["question_id"]: c for c in BL.load_jsonl(out / "contexts.jsonl")}
    return out, resp, ctx


def sheets(name: str) -> dict:
    """Judgement template for the variant. A row whose packet and response text are identical to
    B's is pre-filled from B's reviewed judgement (same input, same output); every other row is
    left for a fresh first-pass judgement and listed in the variant's grounding view."""
    out, resp, ctx = _load(name)
    questions = BL.load_jsonl(BL.EVAL / "questions_dev.jsonl")
    b_resp = {r["query_id"]: r for r in BL.load_jsonl(BL.RUN_RAG / "responses.jsonl")}
    b_ctx = {c["question_id"]: c for c in BL.load_jsonl(BL.RUN_RAG / "contexts.jsonl")}
    b_judg = {j["question_id"]: j for j in BL.load_jsonl(BL.RUN_RAG.parent / "judgments.jsonl") if j["condition"] == "B"}
    rows, changed, view = [], [], [f"# {name} grounding view (rows that differ from B)\n"]
    for q in questions:
        qid, r, c = q["question_id"], resp[q["question_id"]], ctx[q["question_id"]]
        same = c["context_sha256"] == b_ctx[qid]["context_sha256"] and r.get("response_text") == b_resp[qid].get("response_text")
        if same:
            j = json.loads(json.dumps(b_judg[qid]))
            j.update(condition=name, response_id=r["request_fingerprint"], copied_from={"condition": "B", "reason": "identical packet and response text"})
        else:
            changed.append(qid)
            parsed = (r.get("validation") or {}).get("parsed") or {}
            j = {"question_id": qid, "condition": name, "response_id": r["request_fingerprint"], "response_status": BL.response_status(r),
                 "facts": {f["fact_id"]: None for f in q["required_facts"]}, "boundaries": {u["request_id"]: None for u in q["unresolved_requests"]},
                 "E": None, "U": None, "extra_claims": [], "claims": [], "packet_sufficiency": None, "pending": ["answer", "grounding"],
                 "behavior": {"asserted_requested_fact_ids": [], "withheld_known_fact_ids": [], "boundary_compliant_request_ids": [],
                              "asserted_unresolved_request_ids": [], "observed_answer_status": None, "status_mismatch": False}}
            facts = "\n".join(f"  - {f['fact_id']}: {f['text']}" for f in q["required_facts"]) or "  (none)"
            view.append(f"## {qid} ({q['category']}, {q['answerability']})\nQ: {q['question']}\nExpected: {q['expected_answer']}\nFacts:\n{facts}\n"
                        f"Selection: {json.dumps(c['selection'])}\nPACKET:\n{c['context_text']}\n\nANSWER: {parsed.get('answer', '')}\n"
                        f"LIMITATION: {parsed.get('limitation', '')}\nCITATIONS: {parsed.get('citations', [])}\nFLAGS: {(r.get('validation') or {}).get('flags', [])}\n")
        rows.append(j)
    BL.write_jsonl(out / "judgments_template.jsonl", rows)
    (out / "grounding_view.md").write_text("\n".join(view))
    return {"rows": len(rows), "copied_from_B": len(rows) - len(changed), "to_judge": changed}


def score(name: str) -> dict:
    """Per-question scores for the variant (H@5 on its own selected pre-pack groups) and the paired
    comparison with B on the frozen dev set."""
    out, resp, ctx = _load(name)
    questions = BL.load_jsonl(BL.EVAL / "questions_dev.jsonl")
    judg = {j["question_id"]: j for j in BL.load_jsonl(out / "judgments.jsonl")}
    vis = S.Visibility()
    rows = []
    for q in questions:
        qid, r, c, j = q["question_id"], resp[q["question_id"]], ctx[q["question_id"]], judg[q["question_id"]]
        gold = vis.gold_in_exposure(q)
        row = {"question_id": qid, "condition": name, "category": q["category"], "answerability": q["answerability"], "response_status": j["response_status"],
               "selection": c["selection"], "scorer": S.SCORER_VERSION, "spec": S.SPEC_VERSION}
        row.update(S.retrieval_scores(gold, vis.from_groups(c["selection"]["selected_prepack"]), vis.from_packet(c), r.get("delivery")))
        row.update(S.answer_scores(q, j))
        parsed = (r.get("validation") or {}).get("parsed") or {}
        labels = (r.get("validation") or {}).get("inline_labels", []) + list(parsed.get("citations") or [])
        row.update(S.grounding_scores(j, True, labels, set(c["citation_map"])))
        row["behavior"] = S.behaviour_events(q, j, True)
        row["wrong_identity"] = any(x.get("status") == "wrong_identity" for x in j.get("extra_claims") or [])
        row["flags"] = (r.get("validation") or {}).get("flags", [])
        rows.append(row)
    BL.write_jsonl(out / "per_question_scores.jsonl", rows)
    base = {r["question_id"]: r for r in BL.load_jsonl(BL.RUN_RAG.parent / "per_question_scores.jsonl") if r["condition"] == "B"}
    b_judg = {j["question_id"]: j for j in BL.load_jsonl(BL.RUN_RAG.parent / "judgments.jsonl") if j["condition"] == "B"}
    val = lambda row, m: (row.get(m) or {}).get("value") if isinstance(row.get(m), dict) else None

    def pair(metric: str) -> dict:
        d = {r["question_id"]: val(r, metric) - val(base[r["question_id"]], metric) for r in rows
             if val(r, metric) is not None and val(base[r["question_id"]], metric) is not None}
        return {"n": len(d), "mean_delta": sum(d.values()) / len(d) if d else None, "up": sorted(k for k, x in d.items() if x > 0),
                "down": sorted(k for k, x in d.items() if x < 0), "same": sum(x == 0 for x in d.values())}

    n_eligible = {"H": sum(bool(q["required_evidence_sets"]) for q in questions)}
    summary = {"variant": name, "scorer": S.SCORER_VERSION,
               "variant_means": {m: S.macro(rows, m, n_eligible.get(m, len(questions))) for m in ("H", "C", "D", "A", "G", "V", "CC", "CP")},
               "baseline_means": {m: S.macro(list(base.values()), m, n_eligible.get(m, len(questions))) for m in ("H", "C", "D", "A", "G", "V", "CC", "CP")},
               "paired": {m: pair(m) for m in ("H", "D", "A", "G", "C_fact")},
               "paired_A": S.paired({r["question_id"]: val(r, "A") for r in rows}, {k: val(b, "A") for k, b in base.items()}),
               "wrong_identity_answers": {"B": sorted(k for k, j in b_judg.items() if any(x.get("status") == "wrong_identity" for x in j.get("extra_claims") or [])),
                                          name: sorted(r["question_id"] for r in rows if r["wrong_identity"])},
               "new_E_or_U": sorted(r["question_id"] for r in rows if (judg[r["question_id"]].get("E") or judg[r["question_id"]].get("U"))
                                    and not (b_judg[r["question_id"]].get("E") or b_judg[r["question_id"]].get("U"))),
               "behavior": {k: S.rate([r["behavior"][k] for r in rows], len(questions)) for k in ("CAR", "FA_corpus", "UAR", "FA_context")},
               "judgments_sha256": hashlib.sha256((out / "judgments.jsonl").read_bytes()).hexdigest()}
    (out / "comparison_with_B.json").write_text(json.dumps(summary, indent=2, default=str) + "\n")
    return summary


if __name__ == "__main__":
    cmd, name = sys.argv[1], sys.argv[2]
    if cmd == "run":
        print(json.dumps(run(name, execute="--execute" in sys.argv), indent=1))
    elif cmd == "sheets":
        print(json.dumps(sheets(name), indent=1))
    elif cmd == "score":
        print(json.dumps(score(name), indent=1, default=str))
