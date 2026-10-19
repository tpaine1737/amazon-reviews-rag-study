"""Embed chunks with the pinned BGE model and write the exact-search LanceDB table.

Rows are inserted in chunk_id order. After writing, the table is reopened and checked: row count,
schema, vector dimension, and identical top results for a fixed set of probe queries before and
after reopening. Vectors are L2-normalised float32; their SHA-256 (in chunk_id order) identifies
the build.

Output (git-ignored): data/index/lancedb/   Manifest (committed): manifests/index_manifest.json

Run: uv run python -m rag_assessment.index
"""

import hashlib
import json
import platform
import shutil
import time
from datetime import datetime, timezone

import lancedb
import numpy as np
import pyarrow as pa
import sentence_transformers
import torch
from sentence_transformers import SentenceTransformer

from rag_assessment.config import ROOT, load_config

PROBES = [
    "Does this supplement help with sleep?",
    "Are these leggings true to size?",
    "What is the warranty on this massager?",
]


def load_encoder(cfg: dict) -> SentenceTransformer:
    e = cfg["embedding"]
    device = e["device"] if e["device"] != "mps" or torch.backends.mps.is_available() else "cpu"
    return SentenceTransformer(e["model"], revision=e["revision"], device=device)


def encode(model: SentenceTransformer, texts: list[str], batch_size: int) -> np.ndarray:
    v = model.encode(texts, batch_size=batch_size, normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False)
    return v.astype(np.float32)


def search(tbl, qvec: np.ndarray, limit: int) -> list[dict]:
    return tbl.search(qvec).distance_type("cosine").bypass_vector_index().limit(limit).to_list()


def build() -> dict:
    cfg = load_config()
    e, ix = cfg["embedding"], cfg["index"]
    chunks = [json.loads(line) for line in (ROOT / "data/index/chunks.jsonl").open(encoding="utf-8")]
    assert [c["chunk_id"] for c in chunks] == sorted(c["chunk_id"] for c in chunks)

    model = load_encoder(cfg)
    pooling = [type(m).__name__ for m in model]
    t0 = time.time()
    vectors = encode(model, [c["encoder_text"] for c in chunks], e["batch_size"])
    embed_s = time.time() - t0
    assert vectors.shape == (len(chunks), 768) and np.isfinite(vectors).all()
    norms = np.linalg.norm(vectors, axis=1)
    assert np.allclose(norms, 1.0, atol=1e-3)

    schema = pa.schema([
        pa.field("chunk_id", pa.string()),
        pa.field("source_id", pa.string()),
        pa.field("source_type", pa.string()),
        pa.field("parent_asin", pa.string()),
        pa.field("chunk_index", pa.int32()),
        pa.field("encoder_text", pa.string()),
        pa.field("vector", pa.list_(pa.float32(), 768)),
    ])
    table = pa.Table.from_pydict({
        "chunk_id": [c["chunk_id"] for c in chunks],
        "source_id": [c["source_id"] for c in chunks],
        "source_type": [c["source_type"] for c in chunks],
        "parent_asin": [c["parent_asin"] for c in chunks],
        "chunk_index": [c["chunk_index"] for c in chunks],
        "encoder_text": [c["encoder_text"] for c in chunks],
        "vector": list(vectors),
    }, schema=schema)

    path = ROOT / ix["path"]
    shutil.rmtree(path, ignore_errors=True)
    db = lancedb.connect(path)
    tbl = db.create_table(ix["table"], data=table)
    probe_vecs = encode(model, [e["query_instruction"] + q for q in PROBES], e["batch_size"])
    before = [[r["chunk_id"] for r in search(tbl, v, 10)] for v in probe_vecs]
    del tbl, db

    tbl = lancedb.connect(path).open_table(ix["table"])
    after = [[r["chunk_id"] for r in search(tbl, v, 10)] for v in probe_vecs]
    checks = {
        "row_count_matches": tbl.count_rows() == len(chunks),
        "schema_matches": tbl.schema.equals(schema),
        "probe_results_identical_after_reopen": before == after,
        "vectors_finite_and_unit_norm": True,
    }
    assert all(checks.values()), checks

    manifest = {
        "index_version": "index-v1",
        "built_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "config_sha256": cfg["_meta"]["sha256"],
        "corpus_fingerprint": cfg["corpus"]["fingerprint"],
        "chunks_sha256": hashlib.sha256((ROOT / "data/index/chunks.jsonl").read_bytes()).hexdigest(),
        "embedding": {
            "model": e["model"], "revision": e["revision"], "modules": pooling, "device": str(model.device),
            "batch_size": e["batch_size"], "dtype": "float32", "normalized": True, "dim": 768,
            "query_instruction": e["query_instruction"], "seconds": round(embed_s, 1),
            "chunks_per_second": round(len(chunks) / embed_s, 1),
        },
        "vectors_sha256": hashlib.sha256(vectors.tobytes()).hexdigest(),
        "lancedb": {"version": lancedb.__version__, "path": ix["path"], "table": ix["table"], "table_version": tbl.version, "rows": tbl.count_rows(), "metric": "cosine", "ann_index": None},
        "environment": {"python": platform.python_version(), "torch": torch.__version__, "sentence_transformers": sentence_transformers.__version__, "platform": platform.platform()},
        "checks": checks,
        "probe_top3": {q: r[:3] for q, r in zip(PROBES, after)},
    }
    (ROOT / "manifests/index_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


if __name__ == "__main__":
    print(json.dumps(build(), indent=2))
