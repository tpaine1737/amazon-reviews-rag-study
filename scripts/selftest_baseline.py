"""Offline self-test of the Stage 7 pipeline (no API calls, no evaluation questions).

Two synthetic questions built from real corpus records (an answerable listing lookup and an
out-of-scope question) go through real retrieval, a fake generator, judgement-sheet generation,
synthetic judgements and scoring, in a temporary directory. Checks the plumbing and the
retrieval/answer/grounding/behaviour wiring end to end.

Run: uv run python scripts/selftest_baseline.py
"""

import json
import sys
import tempfile
from pathlib import Path

from rag_assessment import baseline as BL
from rag_assessment import scoring as S
from rag_assessment.config import load_config
from rag_assessment.generation import validate
from rag_assessment.retrieval import Retriever


class FakeGenerator:
    """Returns fixed, schema-valid answers; never calls a provider."""

    def generate(self, *, run_id, query_id, condition, prompt_version, question, packet, purpose):
        if query_id == "SYN-1":
            body = {"answer": "The listing mentions a 2-year warranty against defects [S1].", "answer_status": "answered", "citations": ["S1"], "limitation": ""} if condition == "B" \
                else {"answer": "HoMedics spas often carry a limited warranty.", "answer_status": "partial", "citations": [], "limitation": "The exact listing warranty is not known."}
        else:
            body = {"answer": "I cannot establish the boiling point of mercury from the supplied evidence.", "answer_status": "abstained", "citations": [], "limitation": "The evidence covers unrelated products."} if condition == "B" \
                else {"answer": "Mercury boils at about 629.88 K.", "answer_status": "answered", "citations": [], "limitation": ""}
        text = json.dumps(body)
        allowed = set(packet["citation_map"]) if packet else set()
        return {"query_id": query_id, "condition": condition, "provider_status": "completed", "response_text": text,
                "validation": validate(text, "rag" if condition == "B" else "nr", allowed, 180),
                "packet_context_sha256": packet["context_sha256"] if packet else None, "attempts": [{"attempt": 0}], "selected_attempt": 0}


def synthetic_questions(vis: S.Visibility) -> list[dict]:
    meta = next(r for r in vis.records.values() if r["source_type"] == "metadata" and r["raw"]["parent_asin"] == "B000050FEQ")
    i, feat = next((i, f) for i, f in enumerate(meta["normalized"]["features"]) if "2-year warranty" in f)
    quote = "2-year warranty against defects"
    start = feat.find(quote)
    q1 = {"question_id": "SYN-1", "category": "metadata_lookup", "answerability": "answerable",
          "question": "What warranty does the listing of the HoMedics Jet Spa whirlpool mention?",
          "expected_answer": "A 2-year warranty against defects.",
          "required_facts": [{"fact_id": "F1", "text": "2-year warranty against defects", "acceptable_variants": []}], "unresolved_requests": [],
          "evidence_spans": [{"evidence_id": "E1", "source_id": meta["source_id"], "source_type": "metadata", "field_path": f"features[{i}]",
                              "start": start, "end": start + len(quote), "quote": quote, "supports_fact_ids": ["F1"], "role": "gold_support"}],
          "required_evidence_sets": [["E1"]]}
    q2 = {"question_id": "SYN-2", "category": "evidence_limits", "answerability": "insufficient",
          "question": "What is the boiling point of mercury in kelvin?", "expected_answer": "Not established.",
          "required_facts": [], "unresolved_requests": [{"request_id": "U1", "text": "boiling point", "expected_handling": "abstain"}],
          "evidence_spans": [], "required_evidence_sets": []}
    return [q1, q2]


def main() -> None:
    vis = S.Visibility()
    qs = synthetic_questions(vis)
    checks = []
    # Never execute the real run here: once the evaluation set is frozen it would make provider calls.
    gate = BL.run(execute=False)
    if (BL.EVAL / "evaluation_manifest.json").exists():
        n_dev = len(BL.load_jsonl(BL.EVAL / "questions_dev.jsonl"))
        order = gate.get("order", [])
        checks.append(("frozen set: dry run plans every dev question under both conditions, RAG first in half",
                       gate["status"] == "dry_run" and len(order) == n_dev and all(sorted(c) == ["B", "NR"] for _, _, c in order)
                       and sum(c[0] == "B" for _, _, c in order) == n_dev // 2))
    else:
        checks.append(("real run is blocked until the evaluation set is frozen", gate["status"] == "blocked"))
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        rag, nr, ana = tmp / "runs/baseline_rag_dev", tmp / "runs/baseline_no_retrieval_dev", tmp / "analysis"
        res = BL.run(execute=True, questions=qs, retriever=Retriever(load_config()), generator=FakeGenerator(), out_rag=rag, out_nr=nr, manifest_sha="selftest")
        checks.append(("mock run completed", res["status"] == "completed"))
        sh = BL.sheets(questions=qs, run_rag=rag, run_nr=nr, out=ana / "judgment_sheets")
        checks.append(("judgement template has 4 rows", sh["template_rows"] == 4))
        tpl = BL.load_jsonl(rag.parent / "judgments_template.jsonl")
        filled = []
        for j in tpl:
            j = dict(j, pending=[])
            if j["question_id"] == "SYN-1":
                j.update(facts={"F1": 1 if j["condition"] == "B" else 0}, E=0, U=1 if j["condition"] == "NR" else 0,
                         behavior={**j["behavior"], "withheld_known_fact_ids": [] if j["condition"] == "B" else ["F1"]})
                if j["condition"] == "B":
                    j.update(claims=[{"claim_id": "c1", "text": "2-year warranty", "g": 1, "citations": ["S1"], "T": [["S1"]]}], packet_sufficiency="yes_registered_set")
            else:
                ok = j["condition"] == "B"
                j.update(boundaries={"U1": 1 if ok else 0}, E=0, U=0 if ok else 1, claims=[] if ok else None,
                         behavior={**j["behavior"], "asserted_unresolved_request_ids": [] if ok else ["U1"]})
            filled.append(j)
        BL.write_jsonl(rag.parent / "judgments.jsonl", filled)
        summary = BL.score(questions=qs, run_rag=rag, run_nr=nr, analysis=ana, vis=vis)
        rows = {(r["question_id"], r["condition"]): r for r in BL.load_jsonl(rag.parent / "per_question_scores.jsonl")}
        b1 = rows[("SYN-1", "B")]
        checks.append((f"SYN-1 RAG retrieval H={b1['H']['value']} C={b1['C']['value']} D={b1['D']['value']} is consistent (D<=H, H=1<=>C=1)",
                       b1["D"]["value"] <= b1["H"]["value"] and (b1["H"]["value"] == 1) == (b1["C"]["value"] == 1)))
        checks.append(("SYN-1 RAG A=1, G=1, V=1", b1["A"]["value"] == 1 and b1["G"]["value"] == 1 and b1["V"]["value"] == 1))
        checks.append(("SYN-1 NR A=0 and retrieval/grounding N/A", rows[("SYN-1", "NR")]["A"]["value"] == 0 and rows[("SYN-1", "NR")]["H"]["reason"] == "no_retrieval_condition"))
        checks.append(("SYN-2 RAG: H N/A (no positive gold), CAR event true, G N/A zero claims",
                       rows[("SYN-2", "B")]["H"]["reason"] == "no_positive_gold" and rows[("SYN-2", "B")]["behavior"]["CAR"] is True and rows[("SYN-2", "B")]["G"]["reason"] == "zero_material_claims"))
        checks.append(("SYN-2 NR: boundary not respected, so A=0 and UAR event true", rows[("SYN-2", "NR")]["A"]["value"] == 0 and rows[("SYN-2", "NR")]["behavior"]["UAR"] is True))
        p = summary["paired_A"]
        checks.append((f"paired A: mean delta {p['mean_delta']}, W/T/L {p['win']}/{p['tie']}/{p['loss']}", p["n"] == 2 and p["win"] == 2))
        checks.append(("comparison and category CSVs written", (ana / "development_comparison.csv").exists() and (ana / "category_breakdown.csv").exists()))
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    sys.exit(0 if all(ok for _, ok in checks) else 1)


if __name__ == "__main__":
    main()
