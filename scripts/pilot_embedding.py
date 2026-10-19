"""Embedding + vector-store pilot on this machine (run before freezing backend/batch choices).

1. Loads BAAI/bge-base-en-v1.5 at the pinned revision.
2. Measures token lengths of corpus reviews with the BGE tokenizer (chunking need).
3. Times CPU vs MPS encoding on a fixed sample and checks the two backends agree.
4. Writes the sample to LanceDB, reopens it, and runs an exact (index-free) cosine search.

Writes manifests/embedding_pilot.json.
"""

import json
import platform
import random
import shutil
import statistics
import subprocess
import time
from pathlib import Path

import lancedb
import numpy as np
import torch
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parents[1]
MODEL_ID = "BAAI/bge-base-en-v1.5"
REVISION = "a5beb1e3e68b9ab74eb54cfd186867f64f240e1a"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
SAMPLE_SIZE = 512
BATCH_SIZES = [16, 32, 64]
PILOT_DB = ROOT / "data/pilot_lancedb"
OUT = ROOT / "manifests/embedding_pilot.json"


def review_text(r: dict) -> str:
    e = r["exposure"]
    return f"{e['title']}\n{e['text']}".strip()


def time_encode(model: SentenceTransformer, texts: list[str], batch_size: int) -> tuple[float, np.ndarray]:
    model.encode(texts[:batch_size], batch_size=batch_size, normalize_embeddings=True)  # warm-up
    if model.device.type == "mps":
        torch.mps.synchronize()
    t0 = time.perf_counter()
    emb = model.encode(texts, batch_size=batch_size, normalize_embeddings=True, convert_to_numpy=True)
    if model.device.type == "mps":
        torch.mps.synchronize()
    return time.perf_counter() - t0, emb


def main() -> None:
    reviews = [json.loads(l) for l in (ROOT / "data/corpus/reviews.jsonl").open()]
    texts_all = [review_text(r) for r in reviews]
    sample_idx = sorted(random.Random(42).sample(range(len(reviews)), SAMPLE_SIZE))
    sample = [texts_all[i] for i in sample_idx]

    t0 = time.perf_counter()
    cpu_model = SentenceTransformer(MODEL_ID, revision=REVISION, device="cpu")
    load_s = time.perf_counter() - t0
    tok = cpu_model.tokenizer
    lengths = [len(ids) for ids in tok(texts_all, add_special_tokens=True)["input_ids"]]

    results = {"cpu": {}, "mps": {}}
    _, cpu_emb = time_encode(cpu_model, sample, 32)
    for bs in BATCH_SIZES:
        secs, _ = time_encode(cpu_model, sample, bs)
        results["cpu"][bs] = round(SAMPLE_SIZE / secs, 1)

    mps_ok = torch.backends.mps.is_available()
    agreement = None
    if mps_ok:
        mps_model = SentenceTransformer(MODEL_ID, revision=REVISION, device="mps")
        for bs in BATCH_SIZES:
            secs, mps_emb = time_encode(mps_model, sample, bs)
            results["mps"][bs] = round(SAMPLE_SIZE / secs, 1)
        agreement = float(np.min(np.sum(cpu_emb * mps_emb, axis=1)))

    # LanceDB round-trip: write, reopen, exact cosine search without any ANN index.
    shutil.rmtree(PILOT_DB, ignore_errors=True)
    db = lancedb.connect(PILOT_DB)
    rows = [{"source_id": reviews[i]["source_id"], "text": sample[j], "vector": cpu_emb[j].tolist()} for j, i in enumerate(sample_idx)]
    db.create_table("pilot", data=rows)
    del db
    tbl = lancedb.connect(PILOT_DB).open_table("pilot")
    self_hits = 0
    for j in range(20):
        hit = tbl.search(cpu_emb[j]).distance_type("cosine").bypass_vector_index().limit(1).to_list()[0]
        self_hits += hit["source_id"] == rows[j]["source_id"]
    q = cpu_model.encode([QUERY_PREFIX + "Does this supplement help with sleep?"], normalize_embeddings=True)[0]
    top = tbl.search(q).distance_type("cosine").bypass_vector_index().limit(3).to_list()
    shutil.rmtree(PILOT_DB, ignore_errors=True)

    chip = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True).stdout.strip()
    mem_gb = int(subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True).stdout) / 2**30
    report = {
        "hardware": {"chip": chip, "ram_gb": round(mem_gb), "os": f"macOS {platform.mac_ver()[0]}", "python": platform.python_version(), "torch": torch.__version__, "lancedb": lancedb.__version__},
        "model": {"id": MODEL_ID, "revision": REVISION, "dim": cpu_model.get_embedding_dimension(), "max_seq_length": cpu_model.max_seq_length, "load_seconds": round(load_s, 1)},
        "review_token_lengths_bge": {
            "reviews": len(lengths),
            "median": statistics.median(lengths),
            "p90": sorted(lengths)[int(0.9 * len(lengths))],
            "p99": sorted(lengths)[int(0.99 * len(lengths))],
            "max": max(lengths),
            "share_over_320": round(sum(l > 320 for l in lengths) / len(lengths), 4),
            "share_over_512": round(sum(l > 512 for l in lengths) / len(lengths), 4),
        },
        "throughput_texts_per_s": {"sample_size": SAMPLE_SIZE, "note": "review exposure title+text (norm-v1 + exposure-v1), untruncated except model max 512", **results},
        "cpu_mps_min_cosine_agreement": agreement,
        "lancedb_smoke": {"reopen_ok": True, "exact_self_retrieval_top1": f"{self_hits}/20", "example_query_top3": [[t["source_id"], round(1 - t["_distance"], 3), t["text"][:80]] for t in top]},
    }
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
