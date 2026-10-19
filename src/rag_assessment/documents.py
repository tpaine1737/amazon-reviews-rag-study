"""Build retrieval documents and chunks from the frozen corpus (docs-v1 / chunk-v1).

Representation (docs/DECISIONS.md, Stage 3-4):
- one document per canonical source; reviews and metadata stay separate documents;
- review body = labelled title + text from the exposure view; metadata body = labelled title,
  features, description, details and listing snapshot values, in that order;
- review embeddings get the linked metadata product title as an identity prefix (<= 64 BGE
  tokens). The prefix is metadata evidence: it is shown to the generator as its own segment;
- chunks: whole body if <= 320 BGE tokens, otherwise 320-token windows with 40-token overlap.
  Metadata lines are packed whole up to 320 tokens; only a single over-long line is windowed.
  Chunk text is cut from the original string by token offsets, never decoded from tokens.

Outputs (git-ignored): data/index/documents.jsonl, data/index/chunks.jsonl
Manifest (committed): manifests/documents_manifest.json

Run: uv run python -m rag_assessment.documents
"""

import hashlib
import json
import statistics
from pathlib import Path

from transformers import AutoTokenizer

from rag_assessment.config import ROOT, load_config

INDEX_DIR = ROOT / "data/index"
CORPUS_DIR = ROOT / "data/corpus"


def dumps(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


class Chunker:
    def __init__(self, cfg: dict):
        e, d = cfg["embedding"], cfg["documents"]
        self.tok = AutoTokenizer.from_pretrained(e["model"], revision=e["revision"])
        self.max_body = d["body_max_tokens"]
        self.overlap = d["overlap_tokens"]
        self.max_prefix = d["identity_prefix_max_tokens"]
        self.max_input = e["max_input_tokens"]

    def offsets(self, text: str) -> list[tuple[int, int]]:
        return self.tok(text, add_special_tokens=False, return_offsets_mapping=True)["offset_mapping"]

    def count(self, text: str, special: bool = False) -> int:
        return len(self.tok(text, add_special_tokens=special)["input_ids"])

    def windows(self, text: str, base: int = 0) -> list[tuple[int, int]]:
        """Character spans [start, end) of <= max_body-token windows with overlap."""
        offs = self.offsets(text)
        if len(offs) <= self.max_body:
            return [(base, base + len(text))]
        spans, start, step = [], 0, self.max_body - self.overlap
        while True:
            end = min(start + self.max_body, len(offs))
            spans.append((base + offs[start][0], base + offs[end - 1][1]))
            if end == len(offs):
                return spans
            start += step

    def truncate(self, text: str, max_tokens: int) -> tuple[str, bool]:
        offs = self.offsets(text)
        if len(offs) <= max_tokens:
            return text, False
        return text[: offs[max_tokens - 1][1]], True


def review_body(r: dict) -> str:
    e = r["exposure"]
    lines = []
    if e["title"]:
        lines.append(f"Review title: {e['title']}")
    if e["text"]:
        lines.append(f"Review text: {e['text']}")
    return "\n".join(lines)


def metadata_lines(m: dict) -> list[tuple[str, str]]:
    """(field path, rendered line) in the fixed docs-v1 field order."""
    e, t = m["exposure"], m["typed"]
    out = []
    if e.get("title"):
        out.append(("title", f"Product title: {e['title']}"))
    for i, f in enumerate(e.get("features") or []):
        if isinstance(f, str) and f:
            out.append((f"features[{i}]", f"Feature: {f}"))
    for i, d in enumerate(e.get("description") or []):
        if isinstance(d, str) and d:
            out.append((f"description[{i}]", f"Description: {d}"))
    for k, v in sorted((e.get("details") or {}).items()):
        value = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, sort_keys=True)
        if value:
            out.append((f"details.{k}", f"Detail - {k}: {value}"))
    if t.get("price_usd_at_crawl") is not None:
        out.append(("price", f"Listing price at crawl time (USD): {t['price_usd_at_crawl']}"))
    if t.get("average_rating") is not None:
        out.append(("average_rating", f"Listing average rating at crawl time: {t['average_rating']} from {t['rating_number']} ratings"))
    return out


def review_header(r: dict) -> str:
    t, raw = r["typed"], r["raw"]
    parts = [f"product parent_asin {raw['parent_asin']}"]
    if r["field_status"]["asin"] == "valid" and raw["asin"] != raw["parent_asin"]:
        parts.append(f"variant asin {raw['asin']}")
    if t["rating"] is not None:
        parts.append(f"this review's rating: {t['rating']:.0f}/5")
    if t["review_date_utc"]:
        parts.append(f"review date: {t['review_date_utc']}")
    if t["verified_purchase"] is not None:
        parts.append(f"verified purchase: {'yes' if t['verified_purchase'] else 'no'}")
    return "Customer review (" + "; ".join(parts) + ")"


def build(cfg: dict | None = None) -> dict:
    cfg = cfg or load_config()
    d = cfg["documents"]
    ch = Chunker(cfg)
    reviews = [json.loads(line) for line in (CORPUS_DIR / "reviews.jsonl").open(encoding="utf-8")]
    metas = {}
    for line in (CORPUS_DIR / "metadata.jsonl").open(encoding="utf-8"):
        m = json.loads(line)
        metas[m["source_id"]] = m

    documents, chunks = [], []
    prefix_truncated = 0
    review_chunk_counts, meta_chunk_counts, encoder_tokens = [], [], []

    # Metadata documents.
    for sid in sorted(metas):
        m = metas[sid]
        lines = metadata_lines(m)
        body, line_spans, pos = [], [], 0
        for path, text in lines:
            body.append(text)
            line_spans.append((path, pos, pos + len(text)))
            pos += len(text) + 1
        body_text = "\n".join(body)
        documents.append({"document_id": sid, "source_id": sid, "source_type": "metadata", "parent_asin": m["raw"]["parent_asin"], "body": body_text, "field_spans": line_spans})
        # Pack whole lines up to max_body tokens; window a single over-long line.
        groups = []  # (start, end, field paths)
        cur, cur_tokens = [], 0
        for path, s, e in line_spans:
            line_tokens = ch.count(body_text[s:e])
            if line_tokens > ch.max_body:
                if cur:
                    groups.append((cur[0][1], cur[-1][2], [p for p, _, _ in cur]))
                    cur, cur_tokens = [], 0
                groups.extend((ws, we, [path]) for ws, we in ch.windows(body_text[s:e], base=s))
                continue
            if cur and cur_tokens + line_tokens > ch.max_body:
                groups.append((cur[0][1], cur[-1][2], [p for p, _, _ in cur]))
                cur, cur_tokens = [], 0
            cur.append((path, s, e))
            cur_tokens += line_tokens
        if cur:
            groups.append((cur[0][1], cur[-1][2], [p for p, _, _ in cur]))
        for i, (start, end, paths) in enumerate(groups):
            span = (start, end)
            text = body_text[start:end]
            enc = text
            ntok = ch.count(enc, special=True)
            assert ntok <= ch.max_input, (sid, ntok)
            encoder_tokens.append(ntok)
            chunks.append({
                "chunk_id": f"{sid}:c{i:02d}", "source_id": sid, "source_type": "metadata",
                "parent_asin": m["raw"]["parent_asin"], "asin": None, "chunk_index": i, "n_chunks": len(groups),
                "body_span": list(span), "body_text": text, "field_paths": paths,
                "identity": None, "encoder_text": enc, "encoder_tokens": ntok,
                "display_header": f"Product listing metadata (parent_asin {m['raw']['parent_asin']})",
            })
        meta_chunk_counts.append(len(groups))

    # Review documents.
    for r in reviews:
        sid, raw = r["source_id"], r["raw"]
        body_text = review_body(r)
        documents.append({"document_id": sid, "source_id": sid, "source_type": "review", "parent_asin": raw["parent_asin"], "body": body_text})
        identity = None
        links = r["metadata_source_ids"]
        if len(links) == 1 and metas[links[0]]["exposure"].get("title"):
            full = d["identity_prefix_label"] + metas[links[0]]["exposure"]["title"]
            text, cut = ch.truncate(full, ch.max_prefix)
            prefix_truncated += cut
            identity = {"source_id": links[0], "field_path": "title", "text": text, "truncated": cut}
        spans = ch.windows(body_text)
        for i, (s, e) in enumerate(spans):
            text = body_text[s:e]
            enc = f"{identity['text']}\n{text}" if identity else text
            ntok = ch.count(enc, special=True)
            assert ntok <= ch.max_input, (sid, ntok)
            encoder_tokens.append(ntok)
            chunks.append({
                "chunk_id": f"{sid}:c{i:02d}", "source_id": sid, "source_type": "review",
                "parent_asin": raw["parent_asin"], "asin": raw.get("asin"), "chunk_index": i, "n_chunks": len(spans),
                "body_span": [s, e], "body_text": text, "field_paths": ["title", "text"],
                "identity": identity, "encoder_text": enc, "encoder_tokens": ntok,
                "display_header": review_header(r) + (f" [excerpt {i + 1} of {len(spans)}]" if len(spans) > 1 else ""),
            })
        review_chunk_counts.append(len(spans))

    chunks.sort(key=lambda c: c["chunk_id"])
    documents.sort(key=lambda x: x["document_id"])
    assert len({c["chunk_id"] for c in chunks}) == len(chunks), "duplicate chunk_id"

    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    for name, rows in (("documents.jsonl", documents), ("chunks.jsonl", chunks)):
        with (INDEX_DIR / name).open("w", encoding="utf-8", newline="\n") as f:
            for row in rows:
                f.write(dumps(row) + "\n")

    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    manifest = {
        "construction_version": d["construction_version"],
        "chunking_version": d["chunking_version"],
        "config_sha256": cfg["_meta"]["sha256"],
        "corpus_fingerprint": cfg["corpus"]["fingerprint"],
        "settings": {k: d[k] for k in ("body_max_tokens", "overlap_tokens", "identity_prefix_max_tokens", "identity_prefix_label")},
        "counts": {
            "documents": len(documents),
            "review_documents": len(reviews),
            "metadata_documents": len(metas),
            "chunks": len(chunks),
            "review_chunks": sum(review_chunk_counts),
            "metadata_chunks": sum(meta_chunk_counts),
            "reviews_split": sum(c > 1 for c in review_chunk_counts),
            "metadata_split": sum(c > 1 for c in meta_chunk_counts),
            "identity_prefixes": sum(1 for c in chunks if c["identity"] and c["chunk_index"] == 0),
            "identity_prefixes_truncated": prefix_truncated,
        },
        "encoder_tokens_with_special": {"median": statistics.median(encoder_tokens), "max": max(encoder_tokens), "limit": ch.max_input},
        "files": {f"data/index/{n}": sha(INDEX_DIR / n) for n in ("documents.jsonl", "chunks.jsonl")},
    }
    (ROOT / "manifests/documents_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


if __name__ == "__main__":
    print(json.dumps(build(), indent=2))
