"""Run the synthetic metric validity suite (evaluation/metric_sanity_checks.json) plus adapter
checks on real artefacts with synthetic gold. Writes evaluation/metric_sanity_results.json and
exits non-zero if any expectation fails (scorer freeze gate).

Run: uv run python scripts/run_sanity_checks.py
"""

import json
import sys
from collections import defaultdict

from rag_assessment import scoring as S
from rag_assessment.config import ROOT

SUITE = ROOT / "evaluation/metric_sanity_checks.json"
OUT = ROOT / "evaluation/metric_sanity_results.json"


def shown(items):
    d = defaultdict(list)
    for src, field, s, e in items:
        d[(src, field)].append((s, e))
    return dict(d)


def same(got, exp) -> bool:
    if isinstance(exp, str) and exp.startswith("na:"):
        return isinstance(got, dict) and got.get("value") is None and got.get("reason") == exp[3:]
    v = got.get("value") if isinstance(got, dict) else got
    if exp is None or isinstance(exp, bool):
        return v is exp or v == exp
    if isinstance(exp, list):
        return v is not None and all(abs(a - b) < 1e-3 for a, b in zip(v, exp))
    return v is not None and abs(float(v) - float(exp)) < 1e-3


def gold_from(spec):
    return {"question_id": "SYN", "evidence_spans": [{"evidence_id": i, "source_id": s, "field_path": f, "start": a, "end": b} for i, s, f, a, b in spec["evidence"]],
            "required_evidence_sets": spec["sets"]}


def run_suite() -> list[dict]:
    suite = json.loads(SUITE.read_text())
    results = []
    for c in suite["retrieval"]:
        try:
            got = S.retrieval_scores(gold_from(c["gold"]), shown(c["l5"]), shown(c["packet"]), c["delivery"])
            ok = c["expect"] != "error" and all(same(got[k], v) for k, v in c["expect"].items())
        except ValueError as e:
            got, ok = {"error": str(e)}, c["expect"] == "error"
        results.append({"id": c["id"], "case": c["case"], "pass": ok, "got": got, "expect": c["expect"]})
    golds = suite["golds"]
    for c in suite["answers"]:
        g = golds[c["gold"]]
        gold = {"question_id": "SYN", "answerability": g["answerability"],
                "required_facts": [{"fact_id": f} for f in g["facts"]], "unresolved_requests": [{"request_id": r} for r in g["requests"]]}
        try:
            got = {}
            got.update(S.answer_scores(gold, c["j"]))
            got.update(S.grounding_scores(c["j"], c["rag"], c["labels"], set(c["valid_labels"])))
            got.update({k: v for k, v in S.behaviour_events(gold, c["j"], c["rag"]).items()})
            ok = c["expect"] != "error" and all(same(got[k], v) for k, v in c["expect"].items())
        except ValueError as e:
            got, ok = {"error": str(e)}, c["expect"] == "error"
        results.append({"id": c["id"], "case": c["case"], "pass": ok, "got": got, "expect": c["expect"]})
    for c in suite["aggregation"]:
        if "rag" in c:
            p = S.paired({f"q{i}": v for i, v in enumerate(c["rag"])}, {f"q{i}": v for i, v in enumerate(c["nr"])})
            ok = all(same(p[k], v) for k, v in c["expect"].items())
            got = {k: p[k] for k in c["expect"]}
        else:
            b = S.pending_bound(c["values"])
            ok, got = same(b, c["expect"]["bound"]), {"bound": b}
        results.append({"id": c["id"], "case": c["case"], "pass": ok, "got": got, "expect": c["expect"]})
    return results


def adapter_checks() -> list[dict]:
    """Visibility on real chunks/packets with synthetic gold built from canonical text."""
    v = S.Visibility()
    out = []

    def check(name, cond, detail=""):
        out.append({"id": name, "pass": bool(cond), "detail": detail})

    review_chunk = next(c for c in v.chunks.values() if c["source_type"] == "review" and c["n_chunks"] == 1 and c["identity"] and not v.records[c["source_id"]]["exposure"]["masks"])
    rec = v.records[review_chunk["source_id"]]
    text = rec["normalized"]["text"]
    ev = {"evidence_id": "E", "source_id": rec["source_id"], "field_path": "text", "start": 0, "end": min(20, len(text))}
    vis = v.from_groups([review_chunk["chunk_id"]])
    check("A01 review text span visible in its own chunk", S.visible(v.gold_to_exposure(ev), vis))
    other = next(c for c in v.chunks.values() if c["source_type"] == "review" and c["source_id"] != rec["source_id"])
    check("A02 same span not visible from another review", not S.visible(v.gold_to_exposure(ev), v.from_groups([other["chunk_id"]])))
    ident = review_chunk["identity"]
    tev = {"evidence_id": "T", "source_id": ident["source_id"], "field_path": "title", "start": 0, "end": 10}
    check("A03 metadata title prefix visible via identity segment", S.visible(v.gold_to_exposure(tev), vis))
    meta_rec = v.records[ident["source_id"]]
    feats = meta_rec["normalized"].get("features") or []
    if feats:
        fev = {"evidence_id": "F", "source_id": meta_rec["source_id"], "field_path": "features[0]", "start": 0, "end": min(10, len(feats[0]))}
        check("A04 metadata feature NOT visible via identity prefix", not S.visible(v.gold_to_exposure(fev), vis))
    split_review = next(c for c in v.chunks.values() if c["source_type"] == "review" and c["n_chunks"] >= 2)
    sr = v.records[split_review["source_id"]]
    last_ev = {"evidence_id": "L", "source_id": sr["source_id"], "field_path": "text", "start": len(sr["normalized"]["text"]) - 15, "end": len(sr["normalized"]["text"])}
    first_id = f"{sr['source_id']}:c00"
    last_id = f"{sr['source_id']}:c{split_review['n_chunks'] - 1:02d}"
    if not sr["exposure"]["masks"]:
        check("A05 end of long review visible only in its last window", S.visible(v.gold_to_exposure(last_ev), v.from_groups([last_id])) and not S.visible(v.gold_to_exposure(last_ev), v.from_groups([first_id])))
    priced = next(m for m in v.records.values() if m["source_type"] == "metadata" and m["typed"]["price_usd_at_crawl"] is not None)
    pchunks = [c["chunk_id"] for c in v.chunks.values() if c["source_id"] == priced["source_id"]]
    pev = {"evidence_id": "P", "source_id": priced["source_id"], "field_path": "typed.price_usd_at_crawl", "quote": str(priced["typed"]["price_usd_at_crawl"]), "start": None, "end": None}
    check("A06 typed price visible in its metadata document", S.visible(v.gold_to_exposure(pev), v.from_groups(pchunks)))
    masked = next(r for r in v.records.values() if r["source_type"] == "review" and any(m["field"] == "text" for m in r["exposure"]["masks"]))
    m0 = next(m for m in masked["exposure"]["masks"] if m["field"] == "text")
    over = {"evidence_id": "M", "source_id": masked["source_id"], "field_path": "text", "start": m0["start"], "end": m0["end"]}
    check("A07 span over masked text is never visible", v.gold_to_exposure(over)["start"] is None)
    tech = sorted((ROOT / "runs").glob("technical-*/T1_packet.json"))
    if tech:
        packet = json.loads(tech[-1].read_text())
        pv, gv = v.from_packet(packet), v.from_groups([c["chunk_id"] for c in packet["candidates"][:5]])
        sub = all(any(s2 <= s and e <= e2 for s2, e2 in S.merge(gv.get(k, []))) for k, rs in pv.items() for s, e in rs)
        check("A08 delivered packet ranges are a subset of the top-5 group ranges (D <= H precondition)", sub)
    return out


def main() -> None:
    results = run_suite()
    adapters = adapter_checks()
    summary = {"scorer": S.SCORER_VERSION, "spec": S.SPEC_VERSION,
               "suite_passed": sum(r["pass"] for r in results), "suite_total": len(results),
               "adapter_passed": sum(a["pass"] for a in adapters), "adapter_total": len(adapters),
               "failures": [r["id"] for r in results + adapters if not r["pass"]], "results": results, "adapter_checks": adapters}
    OUT.write_text(json.dumps(summary, indent=1, default=str) + "\n")
    for r in results + adapters:
        print(("PASS " if r["pass"] else "FAIL ") + r["id"] + " " + r.get("case", r.get("detail", "")))
    print(f"suite {summary['suite_passed']}/{summary['suite_total']}, adapters {summary['adapter_passed']}/{summary['adapter_total']}")
    sys.exit(0 if not summary["failures"] else 1)


if __name__ == "__main__":
    main()
