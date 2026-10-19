"""Write the evidence snapshot: the canonical records, documents and chunks that the evaluation uses.

With it, every reported metric can be recomputed in a clean environment without downloading and
rebuilding the corpus (scoring.Visibility falls back to it when data/ is absent). It holds only
the sources referenced by the gold evidence of the 30 questions, by the retrieval traces and
packets of every saved run (10 candidates, selections, packet segments and identity titles), and
by the metric adapter checks. Each source is included with all of its chunks. File order follows
the full corpus files, so order-dependent code picks the same records as on the full data.
Records are minimised: the raw Amazon line (reviewer id, image links, original text) is replaced by
its parent_asin/asin, and the SHA-256 of the original corpus line is kept so every record can be
checked against a rebuilt corpus. Documents and chunks are copied byte for byte.

Run (needs the rebuilt corpus and documents under data/):
    uv run python scripts/make_evidence_snapshot.py
"""

import hashlib
import json
from pathlib import Path

from rag_assessment import scoring as S
from rag_assessment.config import ROOT, load_config

OUT = ROOT / "evaluation/evidence_snapshot"
RUN_DIRS = ["runs/baseline_rag_dev", "runs/e1_product_coherent_dev", "runs/e2_distractor_removal_dev",
            "runs/final_test/B", "runs/final_test/E1", "runs/final_test/E2"]


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.open(encoding="utf-8")]


def adapter_picks(v: S.Visibility) -> tuple[set[str], set[str]]:
    """The sources and chunks the adapter checks in scripts/run_sanity_checks.py pick on the full
    data (same expressions, same iteration order)."""
    sources, chunks = set(), set()
    review_chunk = next(c for c in v.chunks.values() if c["source_type"] == "review" and c["n_chunks"] == 1 and c["identity"]
                        and not v.records[c["source_id"]]["exposure"]["masks"])
    other = next(c for c in v.chunks.values() if c["source_type"] == "review" and c["source_id"] != review_chunk["source_id"])
    split_review = next(c for c in v.chunks.values() if c["source_type"] == "review" and c["n_chunks"] >= 2)
    priced = next(m for m in v.records.values() if m["source_type"] == "metadata" and m["typed"]["price_usd_at_crawl"] is not None)
    masked = next(r for r in v.records.values() if r["source_type"] == "review" and any(m["field"] == "text" for m in r["exposure"]["masks"]))
    sources |= {review_chunk["source_id"], review_chunk["identity"]["source_id"], other["source_id"], split_review["source_id"],
                priced["source_id"], masked["source_id"]}
    chunks |= {review_chunk["chunk_id"], other["chunk_id"], split_review["chunk_id"]}
    for tech in sorted((ROOT / "runs").glob("technical-*/T1_packet.json")):
        packet = json.loads(tech.read_text())
        chunks |= {c["chunk_id"] for c in packet["candidates"]}
        for entry in packet["citation_map"].values():
            sources.add(entry["source_id"])
            chunks |= {seg["chunk_id"] for seg in entry["segments"]}
    return sources, chunks


def main() -> None:
    v = S.Visibility(source="full")
    sources, chunk_ids = set(), set()
    for name in ("questions_dev.jsonl", "questions_test.jsonl"):
        for q in load_jsonl(ROOT / "evaluation" / name):
            sources |= {e["source_id"] for e in q["evidence_spans"]}
    for d in RUN_DIRS:
        for r in load_jsonl(ROOT / d / "retrieval.jsonl"):
            chunk_ids |= {c["chunk_id"] for c in r["candidates"]}
            chunk_ids |= set((r.get("selection") or {}).get("selected_prepack", []))
        for c in load_jsonl(ROOT / d / "contexts.jsonl"):
            for entry in c["citation_map"].values():
                sources.add(entry["source_id"])
                chunk_ids |= {seg["chunk_id"] for seg in entry["segments"]}
    s2, c2 = adapter_picks(v)
    sources |= s2
    chunk_ids |= c2
    for cid in chunk_ids:  # each referenced chunk's own source and, for reviews, its identity title source
        c = v.chunks[cid]
        sources.add(c["source_id"])
        if c.get("identity"):
            sources.add(c["identity"]["source_id"])

    OUT.mkdir(parents=True, exist_ok=True)
    files = {"records.jsonl": [ROOT / "data/corpus/reviews.jsonl", ROOT / "data/corpus/metadata.jsonl"],
             "documents.jsonl": [ROOT / "data/index/documents.jsonl"], "chunks.jsonl": [ROOT / "data/index/chunks.jsonl"]}
    keys = {"records.jsonl": "source_id", "documents.jsonl": "document_id", "chunks.jsonl": "source_id"}
    counts, digests = {}, {}
    for out_name, srcs in files.items():
        lines = []
        for src in srcs:  # filter the full files line by line, keeping their order
            for line in src.open(encoding="utf-8"):
                row = json.loads(line)
                if row[keys[out_name]] not in sources:
                    continue
                if out_name == "records.jsonl":  # minimise: drop the raw Amazon line, keep its hash
                    raw = row.pop("raw")
                    row["raw"] = {k: raw.get(k) for k in ("parent_asin", "asin") if k in raw}
                    row["corpus_line_sha256"] = hashlib.sha256(line.rstrip("\n").encode("utf-8")).hexdigest()
                    lines.append(json.dumps(row, ensure_ascii=False) + "\n")
                else:
                    lines.append(line if line.endswith("\n") else line + "\n")
        (OUT / out_name).write_text("".join(lines), encoding="utf-8")
        counts[out_name] = len(lines)
        digests[out_name] = hashlib.sha256((OUT / out_name).read_bytes()).hexdigest()
    cfg = load_config()
    corpus_manifest = json.loads((ROOT / "manifests/corpus_manifest.json").read_text())
    docs_manifest = json.loads((ROOT / "manifests/documents_manifest.json").read_text())
    manifest = {
        "snapshot_version": "evidence-snapshot-v1",
        "purpose": "recompute every reported metric without downloading or rebuilding the corpus",
        "corpus_fingerprint": cfg["corpus"]["fingerprint"],
        "corpus_manifest_fingerprint": corpus_manifest["corpus_fingerprint"],
        "documents_manifest_files": docs_manifest.get("files"),
        "selection_rule": ("sources referenced by the gold evidence of evaluation/questions_{dev,test}.jsonl, by the 10 candidates, "
                           "selections and packet segments (with identity titles) of " + ", ".join(RUN_DIRS) +
                           ", and by the adapter checks in scripts/run_sanity_checks.py; every chunk of each such source; "
                           "documents and chunks copied byte for byte, records minimised (raw Amazon line replaced by "
                           "parent_asin/asin plus the SHA-256 of the original corpus line), original order kept"),
        "sources": len(sources), "counts": counts, "sha256": digests,
        "licence_note": ("Amazon Reviews 2023 has no explicit redistribution licence. The snapshot carries only the records "
                         "used to compute the reported metrics. The full corpus is rebuilt from checksum-verified sources."),
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    size = sum((OUT / n).stat().st_size for n in files)
    print(json.dumps({"sources": len(sources), "counts": counts, "bytes": size}, indent=1))


if __name__ == "__main__":
    main()
