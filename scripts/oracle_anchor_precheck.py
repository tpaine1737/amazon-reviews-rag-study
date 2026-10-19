"""Exploratory, post-hoc pre-check for the proposed next experiment (oracle anchor).

For every saved E1 question whose anchor product was not the asked product, this script computes
offline, from the recorded 10 candidates only, the selection E1 would have made with the correct
(gold) anchor, and compares it with B's 5 nearest and with the actual E1 selection. No retrieval,
model call or score is changed. It reads the spent test set's traces, so its output is a post-hoc
observation that motivates the next experiment. It is not a result and was not used for tuning.

    uv run python scripts/oracle_anchor_precheck.py   -> analysis/oracle_anchor_precheck.json
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS = {"dev": ("runs/e1_product_coherent_dev", "runs/per_question_scores.jsonl", "runs/e1_product_coherent_dev/per_question_scores.jsonl"),
        "test": ("runs/final_test/E1", "runs/final_test/per_question_scores.jsonl", "runs/final_test/per_question_scores.jsonl")}


def load_jsonl(p):
    return [json.loads(line) for line in (ROOT / p).open(encoding="utf-8")]


def oracle_select(cands, target, k=5):
    """E1's selection rule (select-v2-product-coherent) with the anchor fixed to the asked product."""
    first = [c for c in cands if c["parent_asin"] == target][:k]
    rest = [c for c in cands if c["parent_asin"] != target][: k - len(first)]
    return [c["chunk_id"] for c in sorted(first + rest, key=lambda c: c["rank"])]


def main():
    questions = {q["question_id"]: q for name in ("questions_dev.jsonl", "questions_test.jsonl") for q in load_jsonl(f"evaluation/{name}")}
    out = {"note": __doc__.strip().splitlines()[0], "cases": []}
    for split, (e1_dir, b_scores, e1_scores) in RUNS.items():
        b_a = {(r["question_id"]): r["A"]["value"] for r in load_jsonl(b_scores) if r["condition"] == "B"}
        e1_a = {(r["question_id"]): r["A"]["value"] for r in load_jsonl(e1_scores) if r["condition"] == "E1"}
        for r in load_jsonl(f"{e1_dir}/retrieval.jsonl"):
            q = questions[r["question_id"]]
            target = q["scope"]["group_id"]
            if r["selection"]["anchor_parent_asin"] == target:
                continue
            cands = r["candidates"]
            gold = sorted({e["source_id"] for e in q["evidence_spans"] if e["role"] == "gold_support"})
            out["cases"].append({
                "split": split, "question_id": q["question_id"], "answerability": q["answerability"],
                "e1_anchor": r["selection"]["anchor_parent_asin"], "e1_anchor_candidates": r["selection"]["anchor_candidates"],
                "target_candidates_in_top10": sum(c["parent_asin"] == target for c in cands),
                "gold_sources": gold, "gold_sources_in_top10": sorted({c["source_id"] for c in cands} & set(gold)),
                "oracle_selection_equals_B_top5": oracle_select(cands, target) == [c["chunk_id"] for c in cands[:5]],
                "oracle_selection_equals_E1": oracle_select(cands, target) == r["selection"]["selected_prepack"],
                "A_B": b_a.get(q["question_id"]), "A_E1": e1_a.get(q["question_id"]),
            })
    cs = out["cases"]
    out["summary"] = {"wrong_anchor_cases": len(cs), "oracle_equals_B": sum(c["oracle_selection_equals_B_top5"] for c in cs),
                      "e1_losses_vs_B_among_them": [c["question_id"] for c in cs if c["A_E1"] is not None and c["A_B"] is not None and c["A_E1"] < c["A_B"]]}
    (ROOT / "analysis/oracle_anchor_precheck.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out["summary"], indent=1))


if __name__ == "__main__":
    main()
