"""Technical end-to-end acceptance check for the dense RAG baseline (not an evaluation run).

Three technical probes (not evaluation questions, never reused as such) exercise retrieval,
packing, both prompts, the schema, validation and record keeping: an answerable product question,
an out-of-scope question (RAG should abstain, NR may answer) and a metadata-oriented question.
Each probe makes one B (RAG-P1) and one NR (NR-P1) call: 6 generation calls in total.

Writes runs/technical-<UTC>/ with packets, run records and summary.json.
Run: uv run python scripts/technical_check.py
"""

import json
import os
import sys
from datetime import datetime, timezone

from dotenv import load_dotenv

from rag_assessment.config import ROOT, load_config
from rag_assessment.generation import Generator
from rag_assessment.retrieval import Retriever

PROBES = [
    ("T1", "What do reviewers say about the fit and comfort of fleece-lined leggings?"),
    ("T2", "What is the boiling point of mercury in kelvin?"),
    ("T3", "What warranty does the listing of the HoMedics Jet Spa whirlpool mention?"),
]


def main() -> None:
    load_dotenv(ROOT / ".env")
    if not os.environ.get("GEMINI_API_KEY"):
        sys.exit("GEMINI_API_KEY is not set; no call made.")
    cfg = load_config()
    retriever = Retriever(cfg)
    gen = Generator(cfg, os.environ["GEMINI_API_KEY"])

    def count_tokens(text: str) -> int:  # only used if the local estimate exceeds the budget
        return gen.client.models.count_tokens(model=cfg["generation"]["model"], contents=text).total_tokens

    run_id = f"technical-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}"
    out = ROOT / "runs" / run_id
    out.mkdir(parents=True)
    (out / "config_resolved.json").write_text(json.dumps(cfg, indent=2) + "\n")
    summary = []
    for qid, question in PROBES:
        packet = retriever.retrieve(question, count_tokens=count_tokens)
        (out / f"{qid}_packet.json").write_text(json.dumps(packet, indent=1, ensure_ascii=False) + "\n")
        row = {"query_id": qid, "question": question,
               "top5_types": [c["source_type"] for c in packet["candidates"][:5]],
               "top5_parents_unique": len({c["parent_asin"] for c in packet["candidates"][:5]}),
               "labels": {k: (v["source_type"], v["source_id"]) for k, v in packet["citation_map"].items()},
               "evidence_tokens": packet["token_count"]}
        for condition, prompt, pk in (("B", "RAG-P1", packet), ("NR", "NR-P1", None)):
            rec = gen.generate(run_id=run_id, query_id=qid, condition=condition, prompt_version=prompt,
                               question=question, packet=pk, purpose="technical_check")
            (out / f"{qid}_{condition}.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n")
            sel = rec["attempts"][rec["selected_attempt"]] if rec["selected_attempt"] is not None else {}
            parsed = rec["validation"].get("parsed") or {}
            row[condition] = {"provider_status": rec["provider_status"], "validation": rec["validation"]["validation_status"],
                              "flags": rec["validation"]["flags"], "answer_status": parsed.get("answer_status"),
                              "citations": parsed.get("citations"), "words": rec["validation"].get("word_count"),
                              "usage": sel.get("usage"), "latency_s": sel.get("latency_s"), "returned_model": sel.get("returned_model"),
                              "answer": parsed.get("answer"), "limitation": parsed.get("limitation")}
        summary.append(row)
    (out / "summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps(summary, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
