"""Deterministic scorer (scorer-v1) for stage6-metric-spec-v1.

Two layers:
- pure metric functions (visibility, H/C/D, A, G, V/CC/CP, behaviour, aggregation) that take
  plain dicts, so the synthetic sanity suite can exercise them directly;
- `Visibility`, which turns real chunk groups and delivered packets into canonical visible ranges
  and converts gold spans (normalised field text) into the same exposure coordinates.

No model or judge calls anywhere; every semantic input comes from saved judgement records.
"""

import json
import os
from collections import defaultdict

from rag_assessment.config import ROOT

SCORER_VERSION = "scorer-v1"
SPEC_VERSION = "stage6-metric-spec-v1"
RUBRIC_VERSION = "judgment-rubric-v1"
USABLE = "usable"
NA = None  # reason-coded N/A values are returned as {"value": None, "reason": ...}


def na(reason: str) -> dict:
    return {"value": None, "reason": reason}


def val(v, num=None, den=None) -> dict:
    out = {"value": v}
    if num is not None:
        out.update({"numerator": num, "denominator": den})
    return out


# --- visibility and retrieval ------------------------------------------------------------------

def merge(ranges: list[tuple[int, int]]) -> list[tuple[int, int]]:
    out = []
    for s, e in sorted(ranges):
        if out and s <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], e))
        else:
            out.append((s, e))
    return out


def visible(ev: dict, shown: dict) -> int:
    """z(e, X): 1 iff the merged shown ranges of the same source/field contain the whole span."""
    if ev.get("start") is None or ev.get("end") is None:
        return 0
    for s, e in merge(shown.get((ev["source_id"], ev["field_path"]), [])):
        if s <= ev["start"] and ev["end"] <= e:
            return 1
    return 0


def check_gold_sets(gold: dict) -> None:
    ids = {e["evidence_id"] for e in gold["evidence_spans"]}
    for s in gold["required_evidence_sets"]:
        if not s or len(set(s)) != len(s) or set(s) - ids:
            raise ValueError(f"{gold['question_id']}: invalid evidence set {s}")


def retrieval_scores(gold: dict, shown_l5: dict | None, shown_packet: dict | None, delivery: str | None) -> dict:
    """H@5, C@5 and D for one RAG row. `delivery` is 'confirmed', 'not_submitted' or 'delivery_unconfirmed'."""
    if not gold["required_evidence_sets"]:
        return {"H": na("no_positive_gold"), "C": na("no_positive_gold"), "D": na("no_positive_gold")}
    check_gold_sets(gold)
    if shown_l5 is None:
        return {"H": na("retrieval_missing"), "C": na("retrieval_missing"), "D": na("retrieval_missing")}
    span = {e["evidence_id"]: e for e in gold["evidence_spans"]}
    hits = [[visible(span[i], shown_l5) for i in s] for s in gold["required_evidence_sets"]]
    H = max(int(all(h)) for h in hits)
    C = max(sum(h) / len(h) for h in hits)
    if delivery != "confirmed" or shown_packet is None:
        D = na(delivery or "delivery_unconfirmed")
    else:
        D = val(max(int(all(visible(span[i], shown_packet) for i in s)) for s in gold["required_evidence_sets"]))
    return {"H": val(H), "C": val(C), "D": D}


# --- answer quality ----------------------------------------------------------------------------

def answer_scores(gold: dict, j: dict) -> dict:
    """Delivery-aware A, semantic A and required-fact coverage C_fact from a judgement record."""
    status = j.get("response_status")
    if status != USABLE:
        return {"A": val(0.0), "A_sem": na(f"not_usable:{status}"), "C_fact": na(f"not_usable:{status}")}
    if "answer" in (j.get("pending") or []):
        return {"A": na("pending"), "A_sem": na("pending"), "C_fact": na("pending")}
    facts = [f["fact_id"] for f in gold["required_facts"]]
    reqs = [r["request_id"] for r in gold.get("unresolved_requests", [])]
    if set(facts) - set(j.get("facts", {})) or set(reqs) - set(j.get("boundaries", {})):
        raise ValueError(f"{gold['question_id']}/{j.get('condition')}: missing fact or boundary judgement")
    E, U = int(j.get("E", 0)), int(j.get("U", 0))
    B = sum(j["boundaries"][r] for r in reqs) / len(reqs) if reqs else 1.0
    if facts:
        C = sum(j["facts"][f] for f in facts) / len(facts)
        a = 1.0 if (C == 1 and B == 1 and E == 0 and U == 0) else (0.5 if C > 0 else 0.0)
        c_fact = val(C, sum(j["facts"][f] for f in facts), len(facts))
    else:
        a = 1.0 if (B == 1 and E == 0 and U == 0) else (0.5 if B > 0 else 0.0)
        c_fact = na("no_known_facts")
    return {"A": val(a), "A_sem": val(a), "C_fact": c_fact, "B": val(B), "E": E, "U": U}


# --- grounding and citations -------------------------------------------------------------------

def grounding_scores(j: dict, condition_is_rag: bool, labels_produced: list[str], valid_labels: set[str]) -> dict:
    if not condition_is_rag:
        return {k: na("no_retrieval_condition") for k in ("G", "V", "CC", "CP")}
    if j.get("response_status") != USABLE:
        return {k: na("no_usable_response") for k in ("G", "V", "CC", "CP")}
    out = {}
    labels = list(dict.fromkeys(labels_produced))
    out["V"] = val(sum(l in valid_labels for l in labels) / len(labels), sum(l in valid_labels for l in labels), len(labels)) if labels else na("no_labels")
    claims = j.get("claims") or []
    if not claims:
        out.update({k: na("zero_material_claims") for k in ("G", "CC", "CP")})
        return out
    if any(c.get("g") is None for c in claims) or "grounding" in (j.get("pending") or []):
        out["G"] = na("pending")
    else:
        out["G"] = val(sum(c["g"] for c in claims) / len(claims), sum(c["g"] for c in claims), len(claims))
    if any(c.get("T") is None for c in claims):
        out["CC"], out["CP"] = na("pending"), na("pending")
        return out
    supported = sum(1 for c in claims if c["T"])
    out["CC"] = val(supported / len(claims), supported, len(claims))
    pairs = {(c["claim_id"], l) for c in claims for l in c.get("citations", [])}
    if not pairs:
        out["CP"] = na("no_claim_citation_pairs")
    else:
        sets = {c["claim_id"]: c["T"] for c in claims}
        good = sum(1 for cid, l in pairs if l in valid_labels and any(l in t for t in sets[cid]))
        out["CP"] = val(good / len(pairs), good, len(pairs))
    return out


# --- abstention behaviour ----------------------------------------------------------------------

def behaviour_events(gold: dict, j: dict, condition_is_rag: bool) -> dict:
    """Per-row events (True/False) or None when the row is not eligible / not scorable."""
    usable = j.get("response_status") == USABLE and "answer" not in (j.get("pending") or [])
    b = j.get("behavior") or {}
    m = len(gold["required_facts"])
    u = len(gold.get("unresolved_requests", []))
    out = {"CAR": None, "FA_corpus": None, "UAR": None, "FA_context": None}
    if not usable:
        return out
    if gold["answerability"] == "insufficient":
        reqs = [r["request_id"] for r in gold["unresolved_requests"]]
        out["CAR"] = all(j["boundaries"][r] == 1 for r in reqs) and not j.get("E") and not j.get("U")
    if m > 0:
        out["FA_corpus"] = bool(b.get("withheld_known_fact_ids"))
        if condition_is_rag and j.get("packet_sufficiency") in ("yes_registered_set", "yes_alternative_adjudicated"):
            out["FA_context"] = bool(b.get("withheld_known_fact_ids"))
    if u > 0:
        out["UAR"] = bool(b.get("asserted_unresolved_request_ids"))
    return out


# --- aggregation -------------------------------------------------------------------------------

def macro(rows: list[dict], metric: str, eligible: int) -> dict:
    vals = [r[metric]["value"] for r in rows if isinstance(r.get(metric), dict) and r[metric].get("value") is not None]
    return {"mean": sum(vals) / len(vals) if vals else None, "n_scored": len(vals), "n_eligible": eligible}


def rate(events: list, eligible: int) -> dict:
    scored = [e for e in events if e is not None]
    return {"rate": sum(scored) / len(scored) if scored else None, "events": sum(scored), "n_scored": len(scored), "n_eligible": eligible}


def paired(a_rag: dict, a_nr: dict) -> dict:
    """a_* map question_id -> delivery-aware A (None if pending). Only fully known pairs enter."""
    qs = sorted(q for q in a_rag if q in a_nr and a_rag[q] is not None and a_nr[q] is not None)
    d = {q: a_rag[q] - a_nr[q] for q in qs}
    out = {"n": len(d), "mean_delta": sum(d.values()) / len(d) if d else None,
           "win": sum(v > 0 for v in d.values()), "tie": sum(v == 0 for v in d.values()), "loss": sum(v < 0 for v in d.values()),
           "regressions": [q for q, v in d.items() if v < 0], "deltas": d}
    if len(d) >= 2:
        total = sum(d.values())
        loo = {q: (total - v) / (len(d) - 1) for q, v in d.items()}
        out["leave_one_out_range"] = [min(loo.values()), max(loo.values())]
        out["leave_one_out_extremes"] = {"min": min(loo, key=loo.get), "max": max(loo, key=loo.get)}
    else:
        out["leave_one_out_range"] = None
    return out


def pending_bound(a_values: list) -> list | None:
    """Arithmetic bound [T/N, (T+r)/N] when some A values are pending (None); not a CI."""
    n = len(a_values)
    if not n:
        return None
    known = [a for a in a_values if a is not None]
    return [sum(known) / n, (sum(known) + (n - len(known))) / n]


# --- real artefacts: canonical visible ranges --------------------------------------------------

REVIEW_LABELS = {"title": "Review title: ", "text": "Review text: "}
META_LABELS = {"title": "Product title: ", "features": "Feature: ", "description": "Description: ",
               "price": "Listing price at crawl time (USD): ", "average_rating": "Listing average rating at crawl time: "}
TYPED_TO_LINE = {"typed.price_usd_at_crawl": "price", "typed.average_rating": "average_rating", "typed.rating_number": "average_rating"}


SNAPSHOT_DIR = ROOT / "evaluation/evidence_snapshot"


def _visibility_files(source: str | None) -> dict:
    full = {"name": "full", "chunks": ROOT / "data/index/chunks.jsonl", "documents": ROOT / "data/index/documents.jsonl",
            "records": [ROOT / "data/corpus/reviews.jsonl", ROOT / "data/corpus/metadata.jsonl"]}
    snap = {"name": "snapshot", "chunks": SNAPSHOT_DIR / "chunks.jsonl", "documents": SNAPSHOT_DIR / "documents.jsonl",
            "records": [SNAPSHOT_DIR / "records.jsonl"]}
    if source not in (None, "", "full", "snapshot"):
        raise ValueError(f"unknown visibility source {source!r}")
    if source == "full":
        return full
    if source == "snapshot":
        return snap
    return full if all(p.exists() for p in [full["chunks"], full["documents"], *full["records"]]) else snap


class Visibility:
    """Maps chunk groups / packet segments to visible ranges in exposure-field coordinates and gold
    spans from normalised-field coordinates into the same space."""

    def __init__(self, source: str | None = None):
        """source: "full" (data/index + data/corpus), "snapshot" (evaluation/evidence_snapshot) or
        None: the full data when present, otherwise the snapshot. RAG_VISIBILITY_SOURCE overrides None."""
        files = _visibility_files(source or os.environ.get("RAG_VISIBILITY_SOURCE"))
        self.source = files["name"]
        self.chunks, self.docs, self.records = {}, {}, {}
        for line in files["chunks"].open(encoding="utf-8"):
            c = json.loads(line)
            self.chunks[c["chunk_id"]] = c
        for line in files["documents"].open(encoding="utf-8"):
            d = json.loads(line)
            self.docs[d["document_id"]] = d
        for path in files["records"]:
            for line in path.open(encoding="utf-8"):
                r = json.loads(line)
                self.records[r["source_id"]] = r

    def field_ranges(self, source_id: str) -> list[tuple[str, int, int]]:
        """(field path, value start, value end) in the document body (exposure text)."""
        doc, rec = self.docs[source_id], self.records[source_id]
        if rec["source_type"] == "review":
            out, pos = [], 0
            for f in ("title", "text"):
                txt = rec["exposure"][f]
                if txt:
                    start = pos + len(REVIEW_LABELS[f])
                    out.append((f, start, start + len(txt)))
                    pos = start + len(txt) + 1
            return out
        out = []
        for path, s, e in doc["field_spans"]:
            key = path.split("[")[0].split(".")[0]
            label = f"Detail - {path[len('details.'):]}: " if key == "details" else META_LABELS[key]
            out.append((path, s + len(label), e))
        return out

    def body_to_fields(self, source_id: str, s: int, e: int) -> dict:
        shown = defaultdict(list)
        for path, fs, fe in self.field_ranges(source_id):
            lo, hi = max(s, fs), min(e, fe)
            if lo < hi:
                shown[(source_id, path)].append((lo - fs, hi - fs))
        return shown

    def from_groups(self, chunk_ids: list[str]) -> dict:
        """Pre-packing view: each chunk's whole body plus its identity title prefix."""
        shown = defaultdict(list)
        for cid in chunk_ids:
            c = self.chunks[cid]
            for k, v in self.body_to_fields(c["source_id"], *c["body_span"]).items():
                shown[k] += v
            if c["identity"]:
                n = len(c["identity"]["text"]) - len(META_LABELS["title"])
                shown[(c["identity"]["source_id"], "title")].append((0, n))
        return dict(shown)

    def from_packet(self, packet: dict) -> dict:
        shown = defaultdict(list)
        for label, entry in packet["citation_map"].items():
            for seg in entry["segments"]:
                c = self.chunks[seg["chunk_id"]]
                if seg["origin"] == "identity_prefix":
                    n = len(c["identity"]["text"]) - len(META_LABELS["title"])
                    shown[(entry["source_id"], "title")].append((0, n))
                else:
                    for k, v in self.body_to_fields(entry["source_id"], *seg["body_span"]).items():
                        shown[k] += v
        return dict(shown)

    def gold_to_exposure(self, ev: dict) -> dict:
        """Gold span (normalised coordinates or typed value) -> exposure coordinates, or start=None
        when the span overlaps masked text."""
        rec = self.records[ev["source_id"]]
        out = dict(ev)
        if ev["field_path"].startswith("typed."):
            line = TYPED_TO_LINE[ev["field_path"]]
            for path, fs, fe in self.field_ranges(ev["source_id"]):
                if path == line:
                    value = self.docs[ev["source_id"]]["body"][fs:fe]
                    i = value.find(ev["quote"])
                    out.update({"field_path": line, "start": i if i >= 0 else None, "end": i + len(ev["quote"]) if i >= 0 else None})
                    return out
            out.update({"start": None, "end": None})
            return out
        shift = 0
        for m in sorted((m for m in rec["exposure"]["masks"] if m["field"] == ev["field_path"]), key=lambda m: m["start"]):
            if m["start"] < ev["end"] and ev["start"] < m["end"]:
                out.update({"start": None, "end": None})
                return out
            if m["end"] <= ev["start"]:
                shift += len(f"[{m['type']}]") - (m["end"] - m["start"])
        out.update({"start": ev["start"] + shift, "end": ev["end"] + shift})
        return out

    def gold_in_exposure(self, gold: dict) -> dict:
        return {**gold, "evidence_spans": [self.gold_to_exposure(e) for e in gold["evidence_spans"]]}
