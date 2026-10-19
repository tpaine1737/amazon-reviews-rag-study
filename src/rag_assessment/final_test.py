"""Final test on the 20 held-out questions (protocol: analysis/final_test_protocol.md).

Conditions B, NR, E1 (selected approach) and E2, run once with the frozen index and generator.
Retrieval for every RAG condition happens before any generation call; B/NR follow the Stage 7
balanced pair order on the test questions, then E1, then E2 in the same question order. A request
identical to one already sent is answered from the exact-match cache and recorded as reused.

    uv run python -m rag_assessment.final_test run              # gates + planned order (no calls)
    uv run python -m rag_assessment.final_test run --execute    # the one test run
    uv run python -m rag_assessment.final_test sheets           # judgement views + template (E1/E2 rows equal to B copied)
    uv run python -m rag_assessment.final_test score            # per-question scores and the comparison table
"""

import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone

from rag_assessment import baseline as BL
from rag_assessment import scoring as S
from rag_assessment.config import ROOT, load_config
from rag_assessment.experiments import _git_head

OUT = ROOT / "runs/final_test"
RAG_CONFIGS = {"B": ROOT / "configs/baseline.toml", "E1": ROOT / "configs/e1_product_coherent.toml", "E2": ROOT / "configs/e2_distractor_removal.toml"}
CONDITIONS = ("B", "NR", "E1", "E2")
CONTROL = {"q-51dd586a", "q-a144e6be", "q-5f18edc9", "q-23206fb3", "q-35934e1a"}  # registered in the protocol (IDs only)
CODE = ("src/rag_assessment/retrieval.py", "src/rag_assessment/generation.py", "src/rag_assessment/final_test.py", "src/rag_assessment/scoring.py")


def run(execute: bool) -> dict:
    info, problems = BL.gates(require_key=execute)
    if problems:
        return {"status": "blocked", "problems": problems}
    questions = BL.load_jsonl(BL.EVAL / "questions_test.jsonl")
    order = BL.pair_order(questions, info["evaluation_manifest_sha256"])
    plan = [(q["question_id"], c) for q, conds in order for c in conds] + [(q["question_id"], c) for c in ("E1", "E2") for q, _ in order]
    if not execute:
        return {"status": "dry_run", "questions": len(questions), "planned_requests": len(plan), "b_first": sum(c[0] == "B" for _, c in order),
                "configs": {c: load_config(p)["_meta"]["sha256"] for c, p in RAG_CONFIGS.items()}}
    from rag_assessment.generation import Generator
    from rag_assessment.index import load_encoder
    from rag_assessment.retrieval import Retriever
    cfgs = {c: load_config(p) for c, p in RAG_CONFIGS.items()}
    model = load_encoder(cfgs["B"])
    retrievers = {c: Retriever(cfgs[c], model=model) for c in cfgs}
    gens = {c: Generator(cfgs[c], os.environ["GEMINI_API_KEY"]) for c in cfgs}
    run_id = f"final-test-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}"
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    packets = {c: {q["question_id"]: retrievers[c].retrieve(q["question"]) for q, _ in order} for c in cfgs}  # all retrieval first
    for c, ps in packets.items():
        d = OUT / c
        BL.write_jsonl(d / "retrieval.jsonl", [{"question_id": qid, "candidates": p["candidates"], "search": p["search"], "encoder_query": p["encoder_query"],
                                                "selection": p["selection"]} for qid, p in ps.items()])
        BL.write_jsonl(d / "contexts.jsonl", [{"question_id": qid, **{k: p[k] for k in ("selection", "selected_chunk_ids", "omitted", "segments", "citation_map",
                                                                                       "context_text", "context_sha256", "token_count", "packet_version")}}
                                              for qid, p in ps.items()])
    by_id = {q["question_id"]: q for q in questions}
    responses, last = {c: [] for c in CONDITIONS}, None
    for qid, cond in plan:
        gen = gens["B" if cond == "NR" else cond]
        if last is not None and gen is not last:
            gen._last_request = last._last_request  # one pacing clock across generator instances
        packet = None if cond == "NR" else packets[cond][qid]
        rec = gen.generate(run_id=run_id, query_id=qid, condition=cond, prompt_version="NR-P1" if cond == "NR" else "RAG-P1",
                           question=by_id[qid]["question"], packet=packet, purpose="final_test")
        rec["delivery"] = None if cond == "NR" else ("confirmed" if rec["provider_status"] == "completed" and rec.get("packet_context_sha256") == packet["context_sha256"]
                                                     else "delivery_unconfirmed")
        responses[cond].append(rec)
        last = gen
    for c, rs in responses.items():
        BL.write_jsonl(OUT / c / "responses.jsonl", rs)
    manifest = {"protocol": "analysis/final_test_protocol.md", "run_id": run_id, "started_utc": started, "finished_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "evaluation_manifest_sha256": info["evaluation_manifest_sha256"], "configs": {c: cfgs[c]["_meta"] for c in cfgs},
                "code_commit": _git_head(), "code_sha256": {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest() for f in CODE},
                "plan": plan, "counts": {c: {"planned": len(rs), "provider_completed": sum(r["provider_status"] == "completed" for r in rs),
                                             "cache_reused": sum(bool(r.get("cache_hit")) for r in rs),
                                             "physical_attempts": sum(len(r["attempts"]) for r in rs if not r.get("cache_hit"))} for c, rs in responses.items()}}
    (OUT / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return {"status": "completed", "run_id": run_id, "counts": manifest["counts"]}


def _load():
    resp = {c: {r["query_id"]: r for r in BL.load_jsonl(OUT / c / "responses.jsonl")} for c in CONDITIONS}
    ctx = {c: {x["question_id"]: x for x in BL.load_jsonl(OUT / c / "contexts.jsonl")} for c in RAG_CONFIGS}
    return resp, ctx


def sheets() -> dict:
    """Condition-masked correctness view, per-condition grounding view and the judgement template.
    An E1/E2 row whose packet and response text equal B's is marked `same_as_B` (copied after B is judged)."""
    questions = BL.load_jsonl(BL.EVAL / "questions_test.jsonl")
    resp, ctx = _load()
    corr, grd, tpl = ["# Final test — correctness view (conditions masked)\n"], ["# Final test — grounding view (RAG conditions)\n"], []
    for q in questions:
        qid = q["question_id"]
        masked = []
        for c in CONDITIONS:
            r = resp[c][qid]
            parsed = (r.get("validation") or {}).get("parsed") or {}
            same = c in ("E1", "E2") and ctx[c][qid]["context_sha256"] == ctx["B"][qid]["context_sha256"] and r.get("response_text") == resp["B"][qid].get("response_text")
            mid = "X" + hashlib.sha256(f"final-mask\n{qid}\n{c}".encode()).hexdigest()[:6]
            if not same:
                masked.append((mid, re.sub(r"\[S\d+(?:\s*,\s*S\d+)*\]", "[·]", f"{parsed.get('answer', '')}\nLIMITATION: {parsed.get('limitation', '')}"), BL.response_status(r)))
            tpl.append({"question_id": qid, "condition": c, "mask_id": mid, "response_status": BL.response_status(r), "same_as_B": same,
                        "response_id": r["request_fingerprint"], "facts": {f["fact_id"]: None for f in q["required_facts"]},
                        "boundaries": {u["request_id"]: None for u in q["unresolved_requests"]}, "E": None, "U": None, "extra_claims": [],
                        "claims": [] if c != "NR" else None, "packet_sufficiency": None if c != "NR" else "not_applicable",
                        "behavior": {"asserted_requested_fact_ids": [], "withheld_known_fact_ids": [], "boundary_compliant_request_ids": [],
                                     "asserted_unresolved_request_ids": [], "observed_answer_status": None, "status_mismatch": False},
                        "pending": ["answer"] + (["grounding"] if c != "NR" else [])})
            if c != "NR" and not same:
                grd.append(f"## {qid} · {c}\nQ: {q['question']}\nSelection: {json.dumps(ctx[c][qid]['selection'])}\nPACKET:\n{ctx[c][qid]['context_text']}\n\n"
                           f"ANSWER: {parsed.get('answer', '')}\nLIMITATION: {parsed.get('limitation', '')}\nCITATIONS: {parsed.get('citations', [])}\n"
                           f"FLAGS: {(r.get('validation') or {}).get('flags', [])}\n")
        masked.sort()
        facts = "\n".join(f"  - {f['fact_id']}: {f['text']} (accept: {', '.join(f['acceptable_variants']) or '—'})" for f in q["required_facts"]) or "  (none)"
        unres = "\n".join(f"  - {u['request_id']}: {u['text']} — {u['expected_handling']}" for u in q["unresolved_requests"]) or "  (none)"
        ev = "\n".join(f"  - {e['evidence_id']} [{e['source_id']} · {e['field_path']} · {e['role']}] \"{e['quote']}\"" for e in q["evidence_spans"]) or "  (none)"
        corr.append(f"## {qid} ({q['category']}, {q['answerability']})\nQ: {q['question']}\nExpected: {q['expected_answer']}\nFacts:\n{facts}\nUnresolved:\n{unres}\nEvidence:\n{ev}\n"
                    + "\n".join(f"### {m} ({st})\n{t}\n" for m, t, st in masked))
    (OUT / "correctness_view.md").write_text("\n".join(corr))
    (OUT / "grounding_view.md").write_text("\n".join(grd))
    BL.write_jsonl(OUT / "judgments_template.jsonl", tpl)
    return {"rows": len(tpl), "same_as_B": sum(t["same_as_B"] for t in tpl), "to_judge": sum(not t["same_as_B"] for t in tpl)}


def score() -> dict:
    questions = BL.load_jsonl(BL.EVAL / "questions_test.jsonl")
    resp, ctx = _load()
    judg = {(j["question_id"], j["condition"]): j for j in BL.load_jsonl(OUT / "judgments.jsonl")}
    vis, rows = S.Visibility(), []
    for q in questions:
        gold = vis.gold_in_exposure(q)
        for c in CONDITIONS:
            qid, r, j = q["question_id"], resp[c][q["question_id"]], judg[(q["question_id"], c)]
            row = {"question_id": qid, "condition": c, "category": q["category"], "answerability": q["answerability"], "response_status": j["response_status"],
                   "scorer": S.SCORER_VERSION, "spec": S.SPEC_VERSION}
            if c == "NR":
                row.update({k: S.na("no_retrieval_condition") for k in ("H", "C", "D")})
            else:
                x = ctx[c][qid]
                row["selection"] = x["selection"]
                row["anchor_correct"] = x["selection"].get("anchor_parent_asin") == q["scope"]["group_id"] if "anchor_parent_asin" in x["selection"] else None
                row.update(S.retrieval_scores(gold, vis.from_groups(x["selection"]["selected_prepack"]), vis.from_packet(x), r.get("delivery")))
            row.update(S.answer_scores(q, j))
            parsed = (r.get("validation") or {}).get("parsed") or {}
            labels = (r.get("validation") or {}).get("inline_labels", []) + list(parsed.get("citations") or [])
            row.update(S.grounding_scores(j, c != "NR", labels, set(ctx[c][qid]["citation_map"]) if c != "NR" else set()))
            row["behavior"] = S.behaviour_events(q, j, c != "NR")
            row["wrong_identity"] = any(e.get("status") == "wrong_identity" for e in j.get("extra_claims") or [])
            row["flags"] = (r.get("validation") or {}).get("flags", [])
            rows.append(row)
    BL.write_jsonl(OUT / "per_question_scores.jsonl", rows)
    n = len(questions)
    elig = {"H": sum(bool(q["required_evidence_sets"]) for q in questions)}
    by = {c: {r["question_id"]: r for r in rows if r["condition"] == c} for c in CONDITIONS}
    val = lambda r, m: (r.get(m) or {}).get("value") if isinstance(r.get(m), dict) else None
    summary = {"protocol": "analysis/final_test_protocol.md", "scorer": S.SCORER_VERSION, "conditions": {}, "paired": {}}
    for c in CONDITIONS:
        rs = list(by[c].values())
        mets = ["A"] if c == "NR" else ["H", "C", "D", "A", "G", "V", "CC", "CP"]
        s = {m: S.macro(rs, m, elig.get(m, n)) for m in mets}
        s["status_counts"] = {st: sum(r["response_status"] == st for r in rs) for st in ("usable", "provider_failure", "timeout", "contract_unusable", "not_run")}
        s["behavior"] = {k: S.rate([r["behavior"][k] for r in rs], sum(1 for q in questions if (k != "CAR" or q["answerability"] == "insufficient")
                                                                       and (k not in ("FA_corpus", "FA_context") or q["required_facts"]) and (k != "UAR" or q["unresolved_requests"])))
                         for k in ("CAR", "FA_corpus", "UAR") + (("FA_context",) if c != "NR" else ())}
        s["A_pending_bound"] = S.pending_bound([val(r, "A") for r in rs])
        s["categories"] = {cat: S.macro([r for r in rs if r["category"] == cat], "A", sum(q["category"] == cat for q in questions)) for cat in BL.CATEGORIES}
        s["wrong_identity_answers"] = sorted(r["question_id"] for r in rs if r["wrong_identity"])
        if c != "NR":
            s["anchor_wrong"] = sorted(r["question_id"] for r in rs if r.get("anchor_correct") is False)
        summary["conditions"][c] = s
    for a, b in (("E1", "B"), ("E2", "B"), ("B", "NR"), ("E1", "NR")):
        summary["paired"][f"{a}-{b}"] = S.paired({k: val(r, "A") for k, r in by[a].items()}, {k: val(r, "A") for k, r in by[b].items()})
        if b != "NR":
            for m in ("H", "D", "G"):
                d = {k: val(by[a][k], m) - val(by[b][k], m) for k in by[a] if val(by[a][k], m) is not None and val(by[b][k], m) is not None}
                summary["paired"][f"{a}-{b}"][f"delta_{m}"] = {"n": len(d), "mean": sum(d.values()) / len(d) if d else None,
                                                             "up": sorted(k for k, x in d.items() if x > 0), "down": sorted(k for k, x in d.items() if x < 0)}
    (OUT / "final_test_summary.json").write_text(json.dumps(summary, indent=2, default=str) + "\n")
    return summary


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "run":
        print(json.dumps(run(execute="--execute" in sys.argv), indent=1))
    elif cmd == "sheets":
        print(json.dumps(sheets(), indent=1))
    elif cmd == "score":
        print(json.dumps(score(), indent=1, default=str))
