"""Dense retrieval, whole-group packing and the evidence packet (pack-v1).

Flow per question: minimal query normalisation -> BGE query instruction (once) -> exact cosine
search over the whole index -> candidates sorted by (distance, chunk_id), boundary ties resolved by
over-fetching -> top-10 candidates recorded -> 5 chunks selected (B: the 5 nearest; E1: product-coherent, see
`select`) and packed as whole groups -> labels S1..Sn
assigned per canonical source in order of first appearance.

A review group shows the review excerpt plus, the first time a product appears, its metadata title
as a separate identity segment with its own label (origin identity_prefix). Full metadata is shown
only when a metadata chunk is itself retrieved. If the local token estimate exceeds the evidence
budget, the lowest-ranked whole group is dropped (no backfill from ranks 6-10). The packet stores
both the audit view (candidates, omissions, spans) and the exact text sent to the model.
"""

import hashlib
import json
import math
import re
import unicodedata
from collections import defaultdict

import lancedb

from rag_assessment.config import ROOT, load_config
from rag_assessment.index import encode, load_encoder

PACKET_VERSION = "pack-v1.1"  # v1.1: drop a repeated title line only if the full title was shown
_WS = re.compile(r"\s+")


def normalize_query(q: str) -> str:
    return _WS.sub(" ", unicodedata.normalize("NFC", q)).strip()


SELECTION_VERSIONS = {"distance": "select-v1-distance", "product_coherent": "select-v2-product-coherent",
                      "distractor_removal": "select-v3-distractor-removal"}


def anchor_product(cands: list[dict]) -> tuple[str, int]:
    """The parent_asin with the most candidates; ties go to the product whose best chunk ranks highest."""
    counts, best = defaultdict(int), {}
    for c in cands:
        counts[c["parent_asin"]] += 1
        best.setdefault(c["parent_asin"], c["rank"])
    anchor = min(counts, key=lambda pa: (-counts[pa], best[pa]))
    return anchor, counts[anchor]


def select(cands: list[dict], k: int, rule: str = "distance") -> tuple[list[dict], list[dict], dict]:
    """Choose the k groups to pack from the recorded candidates (gold-free).

    distance (B): the k nearest candidates.
    product_coherent (E1, pre-registered in analysis/stage8_hypotheses_e1_preregistration.md): the
    anchor product (`anchor_product`) fills the slots first, the remaining slots take the other
    candidates in rank order, and the selected groups keep their original rank order.
    distractor_removal (E2, registered there after E1): the k nearest, minus the chunks of
    products other than the anchor, without backfill; if none of the k nearest belongs to the
    anchor the rule does not apply and the k nearest are kept.
    """
    nearest, meta = list(cands[:k]), {}
    if rule == "distance":
        chosen = nearest
    elif rule == "product_coherent":
        anchor, n = anchor_product(cands)
        first = [c for c in cands if c["parent_asin"] == anchor][:k]
        rest = [c for c in cands if c["parent_asin"] != anchor][: k - len(first)]
        chosen, meta = sorted(first + rest, key=lambda c: c["rank"]), {"anchor_parent_asin": anchor, "anchor_candidates": n}
    elif rule == "distractor_removal":
        anchor, n = anchor_product(cands)
        kept = [c for c in nearest if c["parent_asin"] == anchor]
        chosen = kept or nearest
        meta = {"anchor_parent_asin": anchor, "anchor_candidates": n, "no_op": not kept}
    else:
        raise ValueError(f"unknown selection rule {rule!r}")
    ids, near_ids = {c["chunk_id"] for c in chosen}, {c["chunk_id"] for c in nearest}
    omitted = [{"chunk_id": c["chunk_id"], "rank": c["rank"],
                "reason": "outside_final_k" if rule == "distance" or (rule == "distractor_removal" and c["chunk_id"] not in near_ids) else "not_selected"}
               for c in cands if c["chunk_id"] not in ids]
    return chosen, omitted, {"rule": rule, "version": SELECTION_VERSIONS[rule], **meta, "selected_prepack": [c["chunk_id"] for c in chosen]}


class Retriever:
    def __init__(self, cfg: dict | None = None, model=None):
        self.cfg = cfg or load_config()
        self.model = model or load_encoder(self.cfg)
        ix = self.cfg["index"]
        self.tbl = lancedb.connect(ROOT / ix["path"]).open_table(ix["table"])
        self.chunks = {}
        for line in (ROOT / "data/index/chunks.jsonl").open(encoding="utf-8"):
            c = json.loads(line)
            self.chunks[c["chunk_id"]] = c
        self.index_manifest = json.loads((ROOT / "manifests/index_manifest.json").read_text())
        self.tokenizer = self.model.tokenizer

    # --- search -------------------------------------------------------------------------------

    def candidates(self, question: str) -> tuple[str, list[dict], dict]:
        r = self.cfg["retrieval"]
        encoder_query = self.cfg["embedding"]["query_instruction"] + normalize_query(question)
        qvec = encode(self.model, [encoder_query], 1)[0]
        depth, limit = r["candidate_depth"], r["overfetch"]
        while True:
            rows = self.tbl.search(qvec).distance_type("cosine").bypass_vector_index().limit(limit).to_list()
            rows.sort(key=lambda x: (x["_distance"], x["chunk_id"]))
            exhausted = len(rows) < limit
            if exhausted or len(rows) <= depth or rows[depth - 1]["_distance"] < rows[-1]["_distance"]:
                break
            limit *= 2  # the boundary tie group may continue past what we read
        top = [
            {"rank": i + 1, "chunk_id": x["chunk_id"], "source_id": x["source_id"], "source_type": x["source_type"],
             "parent_asin": x["parent_asin"], "cosine_distance": float(x["_distance"])}
            for i, x in enumerate(rows[:depth])
        ]
        return encoder_query, top, {"rows_read": len(rows), "final_limit": limit, "metric": "cosine", "exact": True}

    # --- packing ------------------------------------------------------------------------------

    def _render(self, selected: list[dict]) -> dict:
        labels, segments = {}, []
        citation_map = defaultdict(lambda: {"segments": []})
        title_shown: set[str] = set()       # any title text displayed for this metadata source
        full_title_shown: set[str] = set()  # the complete title displayed (not a truncated prefix)

        def label_for(source_id: str, source_type: str, parent: str) -> str:
            if source_id not in labels:
                labels[source_id] = f"S{len(labels) + 1}"
                citation_map[labels[source_id]].update({"source_id": source_id, "source_type": source_type, "parent_asin": parent})
            return labels[source_id]

        for cand in selected:
            c = self.chunks[cand["chunk_id"]]
            if c["source_type"] == "review":
                lab = label_for(c["source_id"], "review", c["parent_asin"])
                text = f"[{lab}] {c['display_header']}\n{c['body_text']}"
                segments.append({"label": lab, "source_id": c["source_id"], "source_type": "review", "origin": "dense_hit", "chunk_id": c["chunk_id"], "text": text})
                citation_map[lab]["segments"].append({"chunk_id": c["chunk_id"], "origin": "dense_hit", "field_paths": c["field_paths"], "body_span": c["body_span"]})
                ident = c["identity"]
                if ident and ident["source_id"] not in title_shown:
                    mlab = label_for(ident["source_id"], "metadata", c["parent_asin"])
                    text = f"[{mlab}] Product listing metadata (parent_asin {c['parent_asin']}): product title only\n{ident['text']}"
                    segments.append({"label": mlab, "source_id": ident["source_id"], "source_type": "metadata", "origin": "identity_prefix", "chunk_id": c["chunk_id"], "text": text})
                    citation_map[mlab]["segments"].append({"chunk_id": c["chunk_id"], "origin": "identity_prefix", "field_paths": ["title"], "truncated": ident["truncated"]})
                    title_shown.add(ident["source_id"])
                    if not ident["truncated"]:
                        full_title_shown.add(ident["source_id"])
            else:
                lab = label_for(c["source_id"], "metadata", c["parent_asin"])
                body, span, paths = c["body_text"], list(c["body_span"]), list(c["field_paths"])
                if paths and paths[0] == "title" and c["source_id"] in full_title_shown and len(paths) > 1:
                    cut = body.index("\n") + 1  # full title already displayed as identity: show only new lines
                    body, span, paths = body[cut:], [span[0] + cut, span[1]], paths[1:]
                text = f"[{lab}] {c['display_header']}\n{body}"
                segments.append({"label": lab, "source_id": c["source_id"], "source_type": "metadata", "origin": "dense_hit", "chunk_id": c["chunk_id"], "text": text})
                citation_map[lab]["segments"].append({"chunk_id": c["chunk_id"], "origin": "dense_hit", "field_paths": paths, "body_span": span})
                if "title" in paths:
                    title_shown.add(c["source_id"])
                    full_title_shown.add(c["source_id"])

        context = "\n\n".join(s["text"] for s in segments)
        return {"segments": segments, "citation_map": dict(citation_map), "context_text": context}

    def _estimate(self, text: str) -> tuple[int, int]:
        bge = len(self.tokenizer(text, add_special_tokens=False)["input_ids"]) if text else 0
        return bge, math.ceil(bge * self.cfg["packing"]["local_estimate_factor"])

    def retrieve(self, question: str, count_tokens=None) -> dict:
        """Return the evidence packet. `count_tokens(text) -> int` is only used when the local
        estimate exceeds the budget (exact Gemini count before dropping a group)."""
        p, r = self.cfg["packing"], self.cfg["retrieval"]
        encoder_query, cands, search_meta = self.candidates(question)
        selected, omitted, selection = select(cands, r["final_k"], r.get("selection", "distance"))
        budget = min(p["evidence_token_budget"], p["input_token_budget"] - p["schema_overhead_reserve"])
        method = "local_estimate"
        while True:
            rendered = self._render(selected)
            bge, est = self._estimate(rendered["context_text"])
            exact = None
            if est > budget and count_tokens is not None:
                exact, method = count_tokens(rendered["context_text"]), "count_tokens"
            if (exact if exact is not None else est) <= budget or not selected:
                break
            dropped = selected.pop()
            omitted.append({"chunk_id": dropped["chunk_id"], "rank": dropped["rank"], "reason": "evidence_token_budget"})
        packet = {
            "packet_version": PACKET_VERSION,
            "question": question,
            "encoder_query": encoder_query,
            "config_sha256": self.cfg["_meta"]["sha256"],
            "corpus_fingerprint": self.cfg["corpus"]["fingerprint"],
            "index": {"vectors_sha256": self.index_manifest["vectors_sha256"], "table_version": self.index_manifest["lancedb"]["table_version"]},
            "candidates": cands,
            "search": search_meta,
            "selection": selection,
            "selected_chunk_ids": [c["chunk_id"] for c in selected],
            "omitted": omitted,
            **rendered,
            "context_sha256": hashlib.sha256(rendered["context_text"].encode("utf-8")).hexdigest(),
            "token_count": {"bge_tokens": bge, "estimate": est, "exact": exact, "method": method, "budget": budget},
        }
        check_packet(packet, self.chunks)
        return packet


def check_packet(packet: dict, chunks: dict) -> None:
    """Acceptance checks: labels resolve only to shown sources/spans; every source is a corpus chunk."""
    cmap = packet["citation_map"]
    shown = set(re.findall(r"^\[(S\d+)\]", packet["context_text"], flags=re.M))
    assert shown == set(cmap), (shown, set(cmap))
    for seg in packet["segments"]:
        c = chunks[seg["chunk_id"]]
        assert cmap[seg["label"]]["source_id"] == seg["source_id"]
        if seg["origin"] == "identity_prefix":
            assert c["identity"] and c["identity"]["source_id"] == seg["source_id"]
        else:
            assert c["source_id"] == seg["source_id"]
    assert all(cid in chunks for cid in packet["selected_chunk_ids"])
