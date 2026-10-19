"""Generate the report figures from saved outputs only (no model calls, no corpus needed).

Inputs: analysis/development_summary.json, runs/per_question_scores.jsonl, the E1/E2 dev runs'
per_question_scores.jsonl and comparison_with_B.json, runs/final_test/final_test_summary.json and
per_question_scores.jsonl, every saved run's retrieval/contexts/responses records,
manifests/{quality_summary,sampling_comparison,documents_manifest}.json and analysis/chronology.json.
Also writes analysis/exploratory_bootstrap.json (exploratory, not pre-registered). Output: figures/*.svg and figures/*.png. The output is deterministic:
fixed SVG hash salt and no date metadata.

    uv run python scripts/make_figures.py                        # all figures
    uv run python scripts/make_figures.py --refresh-chronology   # rewrite analysis/chronology.json from git + run manifests first
"""

import json
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "figures"
COLORS = {"B": "#0072B2", "NR": "#9E9E9E", "E1": "#E69F00", "E2": "#CC79A7"}  # Okabe-Ito, colour-blind safe
LABELS = {"B": "B (dense RAG)", "NR": "NR (no retrieval)", "E1": "E1 (product-coherent, selected)", "E2": "E2 (distractor removal)"}
CATS = [("metadata_lookup", "Metadata\nlookup"), ("single_review_lookup", "Single\nreview"), ("review_plus_metadata", "Review +\nmetadata"),
        ("multi_review_synthesis", "Multi-review\nsynthesis"), ("evidence_limits", "Evidence\nlimits")]
INK, MUTED, GRID = "#1f2328", "#59636e", "#d0d7de"

plt.rcParams.update({
    "svg.hashsalt": "aimultiple-rag-investigation", "svg.fonttype": "path", "font.family": "DejaVu Sans", "font.size": 10,
    "axes.edgecolor": GRID, "axes.labelcolor": INK, "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlecolor": INK,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "axes.grid.axis": "y", "grid.color": "#eaeef2", "grid.linewidth": 0.8, "legend.frameon": False, "figure.dpi": 100,
})


def load_json(p): return json.loads((ROOT / p).read_text())
def load_jsonl(p): return [json.loads(line) for line in (ROOT / p).open(encoding="utf-8")]
def val(row, m): return (row.get(m) or {}).get("value") if isinstance(row.get(m), dict) else None


def save(fig, name):
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / f"{name}.svg", bbox_inches="tight", metadata={"Date": None})
    fig.savefig(OUT / f"{name}.png", bbox_inches="tight", dpi=150, metadata={"Software": None})
    plt.close(fig)


def data():
    dev = load_json("analysis/development_summary.json")
    e1 = load_json("runs/e1_product_coherent_dev/comparison_with_B.json")
    e2 = load_json("runs/e2_distractor_removal_dev/comparison_with_B.json")
    test = load_json("runs/final_test/final_test_summary.json")
    dev_rows = {("B", r["question_id"]): r for r in load_jsonl("runs/per_question_scores.jsonl") if r["condition"] == "B"}
    dev_rows |= {("NR", r["question_id"]): r for r in load_jsonl("runs/per_question_scores.jsonl") if r["condition"] == "NR"}
    dev_rows |= {("E1", r["question_id"]): r for r in load_jsonl("runs/e1_product_coherent_dev/per_question_scores.jsonl")}
    dev_rows |= {("E2", r["question_id"]): r for r in load_jsonl("runs/e2_distractor_removal_dev/per_question_scores.jsonl")}
    test_rows = {(r["condition"], r["question_id"]): r for r in load_jsonl("runs/final_test/per_question_scores.jsonl")}
    means = {
        "dev": {"B": {m: dev["conditions"]["B"][m]["mean"] for m in ("H", "D", "A", "G", "CC", "CP")}, "NR": {"A": dev["conditions"]["NR"]["A"]["mean"]},
                "E1": {m: e1["variant_means"][m]["mean"] for m in ("H", "D", "A", "G", "CC", "CP")},
                "E2": {m: e2["variant_means"][m]["mean"] for m in ("H", "D", "A", "G", "CC", "CP")}},
        "test": {c: {m: test["conditions"][c][m]["mean"] for m in test["conditions"][c] if isinstance(test["conditions"][c][m], dict) and "mean" in test["conditions"][c][m]}
                 for c in ("B", "NR", "E1", "E2")},
    }
    run_dirs = {("dev", "B"): "runs/baseline_rag_dev", ("dev", "E1"): "runs/e1_product_coherent_dev", ("dev", "E2"): "runs/e2_distractor_removal_dev",
                ("test", "B"): "runs/final_test/B", ("test", "E1"): "runs/final_test/E1", ("test", "E2"): "runs/final_test/E2"}
    resp_dirs = {("dev", "NR"): "runs/baseline_no_retrieval_dev", ("test", "NR"): "runs/final_test/NR", **run_dirs}
    retrieval = {k: {x["question_id"]: x for x in load_jsonl(f"{d}/retrieval.jsonl")} for k, d in run_dirs.items()}
    contexts = {k: {x["question_id"]: x for x in load_jsonl(f"{d}/contexts.jsonl")} for k, d in run_dirs.items()}
    responses = {k: {x["query_id"]: x for x in load_jsonl(f"{d}/responses.jsonl")} for k, d in resp_dirs.items()}
    questions = {q["question_id"]: q for name in ("questions_dev.jsonl", "questions_test.jsonl") for q in load_jsonl(f"evaluation/{name}")}
    qids = {"dev": [q["question_id"] for q in load_jsonl("evaluation/questions_dev.jsonl")],
            "test": [q["question_id"] for q in load_jsonl("evaluation/questions_test.jsonl")]}
    return {"dev": dev, "e1": e1, "e2": e2, "test": test, "dev_rows": dev_rows, "test_rows": test_rows, "means": means,
            "retrieval": retrieval, "contexts": contexts, "responses": responses, "questions": questions, "qids": qids}


def num(v):
    """Two decimals unless a third is needed (0.875 stays 0.875)."""
    return f"{v:.3f}" if abs(round(v, 2) - v) > 1e-9 else f"{v:.2f}"


def bar_labels(ax, bars, fmt=None):
    for b in bars:
        h = b.get_height()
        ax.annotate(num(h) if fmt is None else fmt.format(h), (b.get_x() + b.get_width() / 2, h), xytext=(0, 3), textcoords="offset points",
                    ha="center", va="bottom", fontsize=8.5, color=INK)


def fig_answer_scores(d):
    fig, ax = plt.subplots(figsize=(8.6, 4.2))
    splits, conds, w = ["dev", "test"], ["B", "NR", "E1", "E2"], 0.19
    for i, c in enumerate(conds):
        ys = [d["means"][s][c]["A"] for s in splits]
        bars = ax.bar([x + (i - 1.5) * w for x in range(2)], ys, w * 0.92, color=COLORS[c], label=LABELS[c])
        bar_labels(ax, bars)
    ax.set_xticks(range(2), ["Dev (10 questions)", "Test (20 held-out questions, run once)"])
    ax.set_ylim(0, 1.12)
    ax.set_ylabel("Answer score A (question mean, 0 / 0.5 / 1)")
    ax.set_title("Answer quality by condition", pad=34)
    pd, pt = d["dev"]["paired_A"], d["test"]["paired"]
    note = (f"Dev  RAG−NR {pd['mean_delta']:+.2f} ({pd['win']}/{pd['tie']}/{pd['loss']})   E1−B {d['e1']['paired_A']['mean_delta']:+.2f} "
            f"({d['e1']['paired_A']['win']}/{d['e1']['paired_A']['tie']}/{d['e1']['paired_A']['loss']})\n"
            f"Test RAG−NR {pt['B-NR']['mean_delta']:+.3f} ({pt['B-NR']['win']}/{pt['B-NR']['tie']}/{pt['B-NR']['loss']})   "
            f"E1−B {pt['E1-B']['mean_delta']:+.3f} ({pt['E1-B']['win']}/{pt['E1-B']['tie']}/{pt['E1-B']['loss']})   "
            f"E2−B {pt['E2-B']['mean_delta']:+.3f} ({pt['E2-B']['win']}/{pt['E2-B']['tie']}/{pt['E2-B']['loss']})   paired Δ (win/tie/loss)")
    ax.text(0.0, -0.2, note, transform=ax.transAxes, fontsize=8, color=MUTED, va="top", family="DejaVu Sans Mono")
    ax.legend(ncol=4, loc="lower center", bbox_to_anchor=(0.5, 1.0), fontsize=8.5)
    save(fig, "fig1_answer_scores")


def fig_metric_profile(d):
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.9), sharey=True)
    metrics = [("H", "H@5"), ("D", "D"), ("A", "A"), ("G", "G"), ("CC", "CC"), ("CP", "CP")]
    for ax, split in zip(axes, ["dev", "test"]):
        conds = ["B", "E1", "E2"]
        w = 0.26
        for i, c in enumerate(conds):
            ys = [d["means"][split][c].get(m) or 0 for m, _ in metrics]
            ax.bar([x + (i - 1) * w for x in range(len(metrics))], ys, w * 0.92, color=COLORS[c], label=LABELS[c])
        ax.set_xticks(range(len(metrics)), [n for _, n in metrics])
        ax.set_ylim(0, 1.05)
        ax.set_title(f"{'Dev' if split == 'dev' else 'Test'} — RAG conditions", pad=8)
    axes[0].set_ylabel("Score (question mean)")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", bbox_to_anchor=(0.5, 0.98), ncol=3, fontsize=8.5)
    fig.text(0.5, -0.04, "H@5 / D: registered evidence visible in the selected 5 / delivered packet.  G: claims supported by the packet.  "
             "CC / CP: citation coverage / precision.", ha="center", fontsize=8, color=MUTED)
    save(fig, "fig2_metric_profile")


def fig_paired_deltas(d):
    cmap = LinearSegmentedColormap.from_list("div", ["#b2182b", "#f7f7f7", "#2166ac"])
    fig, axes = plt.subplots(1, 2, figsize=(11, 7.6), gridspec_kw={"width_ratios": [1, 1], "wspace": 0.62})
    for ax, split, rows in ((axes[0], "Dev", d["dev_rows"]), (axes[1], "Test", d["test_rows"])):
        qids = sorted({q for _, q in rows})
        cols = [("E1", "B", "E1 − B"), ("E2", "B", "E2 − B"), ("B", "NR", "B − NR")]
        grid = [[val(rows[(a, q)], "A") - val(rows[(b, q)], "A") for a, b, _ in cols] for q in qids]
        ax.imshow(grid, cmap=cmap, vmin=-1, vmax=1, aspect="auto")
        for i, row in enumerate(grid):
            for j, v in enumerate(row):
                ax.text(j, i, "0" if v == 0 else f"{v:+.1f}", ha="center", va="center", fontsize=8, color=INK if abs(v) < 0.75 else "white")
        ax.set_xticks(range(3), [n for _, _, n in cols])
        short = {"metadata_lookup": "meta", "single_review_lookup": "single", "review_plus_metadata": "rev+meta",
                 "multi_review_synthesis": "multi", "evidence_limits": "limits"}
        ax.set_yticks(range(len(qids)), [f"{q} · {short[rows[('B', q)]['category']]}" for q in qids], fontsize=7.5)
        ax.grid(False)
        ax.set_title(f"{split}: per-question ΔA")
        for s in ax.spines.values():
            s.set_visible(False)
    fig.text(0.5, 0.02, "Blue: the first condition scores higher; red: lower. Each question is its own product; one sample per condition.",
             ha="center", fontsize=8, color=MUTED)
    save(fig, "fig3_paired_deltas")


def fig_categories(d):
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.9), sharey=True)
    for ax, split in zip(axes, ["dev", "test"]):
        rows = d["dev_rows"] if split == "dev" else d["test_rows"]
        w = 0.19
        for i, c in enumerate(["B", "NR", "E1", "E2"]):
            ys = []
            for cat, _ in CATS:
                vs = [val(r, "A") for (cc, _), r in rows.items() if cc == c and r["category"] == cat]
                ys.append(sum(vs) / len(vs))
            ax.bar([x + (i - 1.5) * w for x in range(len(CATS))], ys, w * 0.92, color=COLORS[c], label=LABELS[c])
        n = {cat: sum(1 for (cc, _), r in rows.items() if cc == "B" and r["category"] == cat) for cat, _ in CATS}
        ax.set_xticks(range(len(CATS)), [f"{lab}\n(n={n[cat]})" for cat, lab in CATS], fontsize=8)
        ax.set_ylim(0, 1.08)
        ax.set_title(f"{'Dev' if split == 'dev' else 'Test'} — answer score A by category")
    axes[0].set_ylabel("A (category mean)")
    axes[1].legend(loc="upper center", bbox_to_anchor=(-0.05, 1.22), ncol=4, fontsize=8)
    save(fig, "fig4_category_A")


def fig_behaviour(d):
    fig, ax = plt.subplots(figsize=(8.4, 3.6))
    t = d["test"]["conditions"]
    metrics = [("CAR", "Correct abstention\n(insufficient, higher is better)"), ("FA_corpus", "Known fact withheld\n(lower is better)"),
               ("UAR", "Unresolved target asserted\n(lower is better)")]
    w = 0.19
    for i, c in enumerate(["B", "NR", "E1", "E2"]):
        ys = [t[c]["behavior"][m]["rate"] for m, _ in metrics]
        bars = ax.bar([x + (i - 1.5) * w for x in range(len(metrics))], ys, w * 0.92, color=COLORS[c], label=LABELS[c])
        for b, (m, _) in zip(bars, metrics):
            e = t[c]["behavior"][m]
            ax.annotate(f"{e['events']}/{e['n_scored']}", (b.get_x() + b.get_width() / 2, b.get_height()), xytext=(0, 3),
                        textcoords="offset points", ha="center", fontsize=7.5, color=INK)
    ax.set_xticks(range(len(metrics)), [n for _, n in metrics], fontsize=8.5)
    ax.set_ylim(0, 1.18)
    ax.set_ylabel("Rate (test)")
    ax.set_title("Abstention behaviour on the test set")
    ax.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, 1.2), fontsize=8)
    save(fig, "fig5_behaviour")


def fig_identity(d):
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.4), gridspec_kw={"width_ratios": [1.6, 1, 1], "wspace": 0.32})
    ax = axes[0]
    ax.grid(False)
    stages = ["Representation", "Selection", "Generation"]
    # Read-only trace diagnosis of the dev baseline (analysis/stage8_hypotheses_e1_preregistration.md)
    cases = [("q-719acc65", {"Representation": "gold chunk has\nno title; not\nin the top 10"}),
             ("q-74fe36fc", {"Selection": "gold at rank 8,\nbehind another\nmodel", "Generation": "other model's\nreview\nattributed"}),
             ("q-966ed90a", {"Generation": "other product's\nreview attributed\n(packet sufficient)"})]
    for i, (q, marks) in enumerate(cases):
        for j, s in enumerate(stages):
            hit = s in marks
            ax.add_patch(FancyBboxPatch((j - 0.46, 2 - i - 0.4), 0.92, 0.8, boxstyle="round,pad=0.01,rounding_size=0.06",
                                        fc="#fde2c4" if hit else "#f6f8fa", ec="#E69F00" if hit else GRID, lw=1))
            if hit:
                ax.text(j, 2 - i, marks[s], ha="center", va="center", fontsize=7, color=INK, linespacing=1.15)
    ax.set_xlim(-0.55, 2.55)
    ax.set_ylim(-0.55, 2.55)
    ax.set_xticks(range(3), stages, fontsize=8.5)
    ax.set_yticks(range(3), [c[0] for c in reversed(cases)], fontsize=8)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    ax.set_title("Dev: first stage where the\nasked product's evidence is lost")
    ax = axes[1]
    wid = {"dev": {"B": len(d["e1"]["wrong_identity_answers"]["B"]), "E1": len(d["e1"]["wrong_identity_answers"]["E1"]),
                   "E2": len(d["e2"]["wrong_identity_answers"]["E2"])},
           "test": {c: len(d["test"]["conditions"][c]["wrong_identity_answers"]) for c in ("B", "E1", "E2")}}
    w = 0.26
    for i, c in enumerate(["B", "E1", "E2"]):
        bars = ax.bar([x + (i - 1) * w for x in range(2)], [wid["dev"][c], wid["test"][c]], w * 0.92, color=COLORS[c], label=c)
        bar_labels(ax, bars, "{:.0f}")
    ax.set_xticks(range(2), ["Dev (10)", "Test (20)"])
    ax.set_ylim(0, 3)
    ax.set_yticks([0, 1, 2, 3])
    ax.set_title("Answers with a\nwrong-identity claim")
    ax.legend(fontsize=8)
    ax = axes[2]
    anchors = {"Dev": (sum(1 for (c, _), r in d["dev_rows"].items() if c == "E1" and r["selection"]["anchor_parent_asin"] != _gold_parent("dev", r["question_id"])), 10),
               "Test": (len(d["test"]["conditions"]["E1"]["anchor_wrong"]), 20)}
    for i, (k, (wrong, n)) in enumerate(anchors.items()):
        ax.bar(i, n - wrong, 0.55, color="#56B4E9", label="anchor = asked product" if i == 0 else None)
        ax.bar(i, wrong, 0.55, bottom=n - wrong, color="#D55E00", label="anchor = another product" if i == 0 else None)
        ax.text(i + 0.33, n - wrong / 2, f"{wrong}/{n}\nwrong", ha="left", va="center", fontsize=8, color="#D55E00")
    ax.set_xticks(range(2), list(anchors))
    ax.set_ylim(0, 26)
    ax.set_title("E1 anchor product\n(manipulation check)")
    ax.legend(fontsize=7.5, loc="upper left", bbox_to_anchor=(0, 1.0))
    save(fig, "fig6_identity")


_GOLD = {}


def _gold_parent(split, qid):
    if not _GOLD:
        for name in ("questions_dev.jsonl", "questions_test.jsonl"):
            for q in load_jsonl(f"evaluation/{name}"):
                _GOLD[q["question_id"]] = q["scope"]["group_id"]
    return _GOLD[qid]


def fig_corpus():
    qs, sc, dm = load_json("manifests/quality_summary.json"), load_json("manifests/sampling_comparison.json"), load_json("manifests/documents_manifest.json")
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.0), gridspec_kw={"wspace": 0.3})
    ax = axes[0]
    opts = [("A_review_level_sha256 (adopted)", "Review-level hash\n(adopted)"), ("B_product_level_random_shuffle (stage-1 corpus)", "Product-level\nshuffle (Stage 1)"),
            ("C_product_level_sha256", "Product-level\nhash")]
    shares = [sc[k]["largest_parent_share"] * 100 for k, _ in opts]
    bars = ax.bar(range(3), shares, 0.55, color=["#0072B2", "#9E9E9E", "#9E9E9E"])
    for b, (k, _) in zip(bars, opts):
        ax.annotate(f"{b.get_height():.1f}%\n{sc[k]['parents']:,} products", (b.get_x() + b.get_width() / 2, b.get_height()), xytext=(0, 3),
                    textcoords="offset points", ha="center", fontsize=7.5)
    ax.set_xticks(range(3), [n for _, n in opts], fontsize=8)
    ax.set_ylim(0, 15)
    ax.set_ylabel("Largest product's share of reviews (%)")
    ax.set_title("Sampling choice\n(25,000 reviews each)")
    ax = axes[1]
    p = qs["product_depth"]
    bins = [("1", p["parents"] - p["parents_with_2plus"]), ("2", p["parents_with_2plus"] - p["parents_with_3plus"]),
            ("3–4", p["parents_with_3plus"] - p["parents_with_5plus"]), ("5–9", p["parents_with_5plus"] - p["parents_with_10plus"]), ("10+", p["parents_with_10plus"])]
    bars = ax.bar(range(5), [v for _, v in bins], 0.6, color="#0072B2")
    bar_labels(ax, bars, "{:,.0f}")
    ax.set_xticks(range(5), [k for k, _ in bins])
    ax.set_xlabel("Reviews per product in corpus-v1")
    ax.set_ylabel("Products")
    ax.set_title(f"Corpus-v1: {p['parents']:,} products\n(100% metadata match)")
    ax = axes[2]
    c = dm["counts"]
    parts = [("Review chunks", c["review_chunks"], "#0072B2"), ("Metadata chunks\nwith title", c["metadata_chunks"] - 2524, "#56B4E9"),
             ("Metadata chunks\nwithout title (H1)", 2524, "#E69F00")]
    left = 0
    for name, v, col in parts:
        ax.barh(0, v, left=left, color=col, height=0.5)
        if v > 4000:
            ax.text(left + v / 2, 0, f"{v:,}", ha="center", va="center", fontsize=8, color="white" if col != "#56B4E9" else INK)
        else:
            ax.annotate(f"{v:,}", (left + v / 2, 0.25), xytext=(0, 8), textcoords="offset points", ha="center", fontsize=8, color=INK)
        left += v
    ax.set_yticks([])
    ax.set_xlim(0, left)
    ax.grid(False)
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=col) for _, _, col in parts], labels=[n for n, _, _ in parts], fontsize=7.5,
              loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3)
    ax.set_title(f"{c['chunks']:,} chunks\n(≤ 320 BGE tokens each)")
    save(fig, "fig7_corpus")


def refresh_chronology():
    log = subprocess.run(["git", "log", "--reverse", "--format=%h|%ad|%s", "--date=iso-strict"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    events = [{"time": t, "kind": "commit", "ref": h, "event": s} for h, t, s in (line.split("|", 2) for line in log.strip().splitlines())]
    runs = [("runs/baseline_rag_dev/run_manifest.json", "Dev baseline run (B + NR)"), ("runs/e1_product_coherent_dev/run_manifest.json", "E1 run (dev)"),
            ("runs/e2_distractor_removal_dev/run_manifest.json", "E2 run (dev)"), ("runs/final_test/run_manifest.json", "Final test run")]
    for path, name in runs:
        m = load_json(path)
        events.append({"time": m["started_utc"], "kind": "run", "ref": m["run_id"], "event": name})
    from datetime import datetime
    events.sort(key=lambda e: datetime.fromisoformat(e["time"]))
    (ROOT / "analysis/chronology.json").write_text(json.dumps({"note": "commits (git, +03:00) and run starts (UTC) in time order",
                                                               "events": events}, indent=2) + "\n")


def fig_timeline():
    from datetime import datetime, timedelta, timezone
    ev = load_json("analysis/chronology.json")["events"]
    key = {"7c9d3aa": "Repo start", "b4a34f5": "corpus-v1\nfrozen", "374c5b4": "RAG baseline\nbuilt", "420e0d5": "Eval drafts\ncommitted",
           "9010b3b": "Metrics + scorer\n+ validity suite", "e67c7eb": "eval-v1 frozen\n(blind review)", "fe7d8b2": "Dev baseline\njudged",
           "73b264c": "H1–H4 + E1\npre-registered", "6f47490": "E1 results;\nE2 registered", "3080800": "Approach + test\nprotocol fixed",
           "59f7a1d": "Final test\njudged", "2ae17b7": "Report"}
    local = timezone(timedelta(hours=3))
    pts = [(datetime.fromisoformat(e["time"]).astimezone(local), e) for e in ev if (e["kind"] == "commit" and e["ref"] in key) or e["kind"] == "run"]
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12.5, 7.2), gridspec_kw={"height_ratios": [1.15, 1.15], "hspace": 0.5})
    t0 = pts[0][0]
    zoom_from = next(t for t, e in pts if e["kind"] == "commit" and e["ref"] == "73b264c") - timedelta(minutes=8)

    def draw(ax, items, xfun, label_of, levels):
        ax.grid(False)
        ax.axhline(0, color=GRID, lw=2, zorder=0)
        for i, (t, e) in enumerate(items):
            run = e["kind"] == "run"
            x = xfun(t)
            ax.scatter([x], [0], s=55 if not run else 48, color="#D55E00" if run else "#0072B2", zorder=3, marker="D" if run else "o")
            y = levels[i % len(levels)]
            ax.plot([x, x], [0, y * 0.82], color=GRID, lw=0.8, zorder=1)
            ax.text(x, y, label_of(t, e), ha="center", va="center", fontsize=7.2, color="#D55E00" if run else INK, linespacing=1.15)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)

    def label(t, e):
        return (e["event"].replace(" (", "\n(") if e["kind"] == "run" else key[e["ref"]]) + f"\n{t:%H:%M}"

    early = [(t, e) for t, e in pts if t < zoom_from]
    draw(ax1, early, lambda t: (t - t0).total_seconds() / 3600, label, [0.7, -0.7, 1.55, -1.55])
    ax1.set_ylim(-2.2, 2.2)
    ax1.set_xlim(-0.3, (zoom_from - t0).total_seconds() / 3600 + 0.2)
    ax1.set_xlabel("Hours since repository start (2026-10-19, +03:00)")
    ax1.set_title("Decision chronology — build, evaluation set and dev baseline")
    late = [(t, e) for t, e in pts if t >= zoom_from]
    draw(ax2, late, lambda t: (t - zoom_from).total_seconds() / 60, label, [0.7, -0.7, 1.3, -1.3])
    ax2.set_ylim(-1.85, 1.85)
    ax2.set_xlim(-2, (late[-1][0] - zoom_from).total_seconds() / 60 + 3)
    ax2.set_xticks(range(0, int((late[-1][0] - zoom_from).total_seconds() / 60) + 4, 10),
                   [f"{(zoom_from + timedelta(minutes=m)):%H:%M}" for m in range(0, int((late[-1][0] - zoom_from).total_seconds() / 60) + 4, 10)])
    ax2.set_xlabel("Clock time (+03:00)")
    ax2.set_title("Zoom: every registration commit precedes the run it describes")
    gaps = [("73b264c", "E1 run (dev)"), ("6f47490", "E2 run (dev)"), ("3080800", "Final test run")]
    for ref, run_name in gaps:
        tc = next(t for t, e in late if e["kind"] == "commit" and e["ref"] == ref)
        tr = next(t for t, e in late if e["kind"] == "run" and e["event"] == run_name)
        x1, x2 = (tc - zoom_from).total_seconds() / 60, (tr - zoom_from).total_seconds() / 60
        ax2.annotate("", (x2, -0.22), (x1, -0.22), arrowprops={"arrowstyle": "-|>", "color": "#009E73", "lw": 1.2})
        secs = int((tr - tc).total_seconds())
        ax2.text((x1 + x2) / 2, -0.42, f"+{secs // 60}m{secs % 60:02d}s", ha="center", fontsize=7, color="#009E73")
    ax2.scatter([], [], color="#0072B2", label="commit (git)")
    ax2.scatter([], [], color="#D55E00", marker="D", label="model run start")
    ax2.plot([], [], color="#009E73", label="registration → run")
    ax2.legend(loc="lower left", fontsize=7.5, ncol=1)
    save(fig, "fig8_timeline")


def fig_pipeline():
    fig, ax = plt.subplots(figsize=(13, 3.6))
    ax.set_xlim(0, 12.4)
    ax.set_ylim(0, 3.3)
    ax.axis("off")
    boxes = [(0.1, "Amazon Reviews\n2023 (Health &\nPersonal Care)", "25,000 reviews\n11,794 products"),
             (1.85, "Documents\n+ chunks", "review / metadata\n≤ 320 tokens,\ntitle prefix"),
             (3.6, "BGE-base-en-v1.5", "768-d, pinned,\nCLS, normalised"),
             (5.35, "LanceDB\nexact cosine", "10 candidates\nrecorded"),
             (7.1, "Select 5 groups", "B: nearest 5\nE1: product-coherent\nE2: drop distractors"),
             (8.85, "Pack + prompt", "S-labels, 3,000-token\nbudget, RAG-P1"),
             (10.6, "gemini-3.5-\nflash-lite", "JSON: answer,\ncitations, status,\nlimitation")]
    for x, title, sub in boxes:
        hl = title == "Select 5 groups"
        ax.add_patch(FancyBboxPatch((x, 1.15), 1.5, 1.55, boxstyle="round,pad=0.02,rounding_size=0.12", fc="#fff4e0" if hl else "#f6f8fa",
                                    ec="#E69F00" if hl else GRID, lw=1.4 if hl else 1))
        ax.text(x + 0.75, 2.33, title, ha="center", va="center", fontsize=8, weight="bold", color=INK, linespacing=1.1)
        ax.text(x + 0.75, 1.6, sub, ha="center", va="center", fontsize=7, color=MUTED, linespacing=1.15)
    for (x, _, _), (x2, _, _) in zip(boxes, boxes[1:]):
        ax.add_patch(FancyArrowPatch((x + 1.52, 1.92), (x2 - 0.02, 1.92), arrowstyle="-|>", mutation_scale=10, color=MUTED, lw=1))
    ax.text(6.2, 0.62, "Evaluation: 30 questions (10 dev / 20 test) with exact evidence spans  →  validator (flags, never repairs)\n"
            "→  Claude first pass + user second review  →  scorer-v1 (H@5, C, D, A, G, V/CC/CP, CAR / FA / UAR)",
            ha="center", va="center", fontsize=7.5, color=MUTED, linespacing=1.4)
    ax.text(6.2, 3.1, "Same generator without retrieval = NR baseline (NR-P1). The experiments change only the selection step (highlighted).",
            ha="center", fontsize=8, color=INK)
    save(fig, "fig9_pipeline")



# --- deeper analysis (approved additions) -------------------------------------------------------

def rows_of(d, split):
    return d["dev_rows"] if split == "dev" else d["test_rows"]


def fig_paired_outcomes(d):
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.3), sharey=True)
    pairs = [("E1", "B"), ("E2", "B"), ("B", "NR"), ("E1", "NR")]
    for ax, split in zip(axes, ["dev", "test"]):
        rows, qids = rows_of(d, split), d["qids"][split]
        for i, (a, b) in enumerate(pairs):
            dl = [val(rows[(a, q)], "A") - val(rows[(b, q)], "A") for q in qids]
            w, t_, l_ = sum(x > 0 for x in dl), sum(x == 0 for x in dl), sum(x < 0 for x in dl)
            left = 0
            for n, col, lab in ((w, "#1a7f37", "win"), (t_, "#d0d7de", "tie"), (l_, "#b42318", "loss")):
                ax.barh(i, n, left=left, color=col, label=lab if i == 0 else None)
                if n:
                    ax.text(left + n / 2, i, str(n), ha="center", va="center", fontsize=8.5, color="white" if col != "#d0d7de" else INK)
                left += n
            m = sum(dl) / len(dl)
            ax.text(left + 0.25, i, f"mean Δ {'+' if m >= 0 else '−'}{num(abs(m))}", va="center", fontsize=8.5, color=MUTED)
        ax.set_yticks(range(4), [f"{a} vs {b}" for a, b in pairs])
        ax.set_title(f"{'Dev' if split == 'dev' else 'Test'} ({len(qids)} questions)")
        ax.grid(False)
        ax.invert_yaxis()
        ax.set_xlim(0, len(qids) * 1.32)
        ax.set_xlabel("Questions")
    axes[0].legend(ncol=3, loc="upper center", bbox_to_anchor=(1.05, -0.22))
    fig.suptitle("Paired outcomes per question (answer score A): E1 vs B is mostly ties; RAG vs NR is almost all wins", fontweight="bold", y=1.04)
    save(fig, "fig10_paired_outcomes")


def fig_dev_to_test(d):
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.4))
    for ax, (m, name, lo) in zip(axes, [("A", "Answer score A", -0.05), ("H", "H@5", 0.6), ("G", "Grounding G", 0.6)]):
        for i, c in enumerate(["B", "NR", "E1", "E2"]):
            if m not in d["means"]["dev"][c]:
                ax.text(lo + 0.02, i, "n/a (no retrieval)", va="center", fontsize=8, color=MUTED)
                continue
            a, b = d["means"]["dev"][c][m], d["means"]["test"][c][m]
            ax.plot([a, b], [i, i], color=GRID, lw=3, zorder=1)
            ax.scatter([a], [i], color="white", edgecolor=COLORS[c], s=62, zorder=2, lw=2)
            ax.scatter([b], [i], color=COLORS[c], s=62, zorder=3)
        ax.set_yticks(range(4), ["B", "NR", "E1", "E2"])
        ax.invert_yaxis()
        ax.set_xlim(lo, 1.05)
        ax.set_title(name)
        ax.grid(axis="x")
        ax.grid(axis="y", visible=False)
    axes[0].scatter([], [], color="white", edgecolor=INK, label="dev")
    axes[0].scatter([], [], color=INK, label="test")
    axes[0].legend(loc="lower left", fontsize=8)
    fig.suptitle("Dev → test: E1's coverage and grounding gains carried over; its answer gain did not (hollow = dev, filled = test)",
                 fontweight="bold", y=1.04)
    save(fig, "fig11_dev_to_test")


def fig_packet_composition(d):
    fig, axes = plt.subplots(1, 4, figsize=(14, 3.6), gridspec_kw={"width_ratios": [1.5, 1, 1, 1], "wspace": 0.3})
    labs, cols, data_coh, groups, tokens, products = [], [], [], [], [], []
    for split in ("dev", "test"):
        for c in ("B", "E1", "E2"):
            coh, g, tk, pr = [], [], [], []
            for q, r in d["retrieval"][(split, c)].items():
                target = d["questions"][q]["scope"]["group_id"]
                pa = {x["chunk_id"]: x["parent_asin"] for x in r["candidates"]}
                sel = r["selection"]["selected_prepack"] if r.get("selection") else [x["chunk_id"] for x in r["candidates"][:5]]
                coh.append(sum(pa[s] == target for s in sel) / len(sel))
                x = d["contexts"][(split, c)][q]
                g.append(len(x["selected_chunk_ids"]))
                tk.append(x["token_count"]["estimate"])
                pr.append(len({e["parent_asin"] for e in x["citation_map"].values()}))
            labs.append(f"{split}\n{c}")
            cols.append(COLORS[c])
            data_coh.append(coh)
            groups.append(sum(g) / len(g))
            tokens.append(sum(tk) / len(tk))
            products.append(sum(pr) / len(pr))
    ax = axes[0]
    bp = ax.boxplot(data_coh, patch_artist=True, widths=0.55, medianprops={"color": INK})
    for b, col in zip(bp["boxes"], cols):
        b.set_facecolor(col)
        b.set_alpha(0.6)
    for i, dd in enumerate(data_coh):
        import numpy as np
        ax.scatter(np.random.default_rng(i).normal(i + 1, 0.05, len(dd)), dd, s=10, color=INK, alpha=0.5, zorder=3)
        ax.text(i + 1, 1.08, f"{sum(dd) / len(dd):.2f}", ha="center", fontsize=8, color=MUTED)
    ax.set_xticks(range(1, 7), labs, fontsize=8)
    ax.set_ylim(-0.05, 1.16)
    ax.set_title("Asked-product share of selected chunks")
    for ax, vals, name in ((axes[1], groups, "Groups packed"), (axes[2], tokens, "Evidence tokens (estimate)"), (axes[3], products, "Distinct products in packet")):
        ax.bar(range(6), vals, color=cols, alpha=0.85)
        ax.set_xticks(range(6), labs, fontsize=8)
        ax.set_title(name)
        for i, v in enumerate(vals):
            ax.text(i, v, f"{v:.1f}" if v < 100 else f"{v:.0f}", ha="center", va="bottom", fontsize=8)
    fig.suptitle("What each RAG condition selected and sent: E2 is product-pure but sends about half the evidence; E1 stays close to B in size",
                 fontweight="bold", y=1.05)
    save(fig, "fig12_packet_composition")


def fig_anchor_diagnostic(d):
    from collections import Counter
    fig, ax = plt.subplots(figsize=(6.8, 4.3))
    pts = Counter()
    for split in ("dev", "test"):
        for q, r in d["retrieval"][(split, "E1")].items():
            target = d["questions"][q]["scope"]["group_id"]
            t_n = sum(c["parent_asin"] == target for c in r["candidates"])
            ok = r["selection"]["anchor_parent_asin"] == target
            pts[(t_n, r["selection"]["anchor_candidates"], ok)] += 1
    for (t_n, a_n, ok), n in sorted(pts.items()):
        x = t_n + (0.13 if not ok else 0)
        ax.scatter(x, a_n, s=70 + 55 * n, color="#56B4E9" if ok else "#D55E00", alpha=0.85, edgecolor="white", zorder=3)
        ax.text(x, a_n, str(n), ha="center", va="center", fontsize=8, color="white", zorder=4)
    ax.plot([0, 7], [0, 7], color=GRID, ls="--", zorder=1)
    ax.set_xlim(0, 7)
    ax.set_ylim(0, 7)
    ax.set_xlabel("Asked product's chunks among the 10 candidates")
    ax.set_ylabel("Anchor product's chunks among the 10 candidates")
    ax.scatter([], [], color="#56B4E9", label="anchor = asked product")
    ax.scatter([], [], color="#D55E00", label="anchor = another product")
    ax.legend(fontsize=8, loc="upper left")
    ax.set_title("E1's anchor fails only where the asked product has 1–2 candidates\n(30 questions; bubble = number of questions)")
    save(fig, "fig13_anchor_diagnostic")


def fig_citation_behaviour(d):
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.4))
    m1, m2, labs, cols = [], [], [], []
    for split in ("dev", "test"):
        for c in ("B", "E1", "E2"):
            rs = [d["responses"][(split, c)][q] for q in d["qids"][split]]
            ans = [r for r in rs if (r["validation"].get("parsed") or {}).get("answer_status") != "abstained"]
            m1.append(100 * sum(not r["validation"]["inline_labels"] for r in ans) / len(ans))
            m2.append(100 * sum("citation_list_mismatch" in r["validation"]["flags"] for r in rs) / len(rs))
            labs.append(f"{split}\n{c}")
            cols.append(COLORS[c])
    for ax, m, name in ((axes[0], m1, "Non-abstaining answers with no inline [S] label (%)"), (axes[1], m2, "Answers flagged citation_list_mismatch (%)")):
        ax.bar(range(6), m, color=cols, alpha=0.85)
        ax.set_xticks(range(6), labs, fontsize=8)
        ax.set_title(name, fontsize=10)
        ax.set_ylim(0, max(m) * 1.25 + 1)
        for i, x in enumerate(m):
            ax.text(i, x, f"{x:.0f}%", ha="center", va="bottom", fontsize=8)
    fig.suptitle("Citation behaviour: citation coverage (CC) is lowest where more answers carry no inline [S] label (E2 dev, E1 test)",
                 fontweight="bold", y=1.04)
    save(fig, "fig14_citation_behaviour")


def fig_status_length(d):
    import numpy as np
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6))
    conds = ["B", "NR", "E1", "E2"]
    labs = [f"{s}\n{c}" for s in ("dev", "test") for c in conds]
    scol = {"answered": "#1a7f37", "partial": "#E69F00", "abstained": "#9E9E9E"}
    bottom = np.zeros(8)
    for st in ("answered", "partial", "abstained"):
        vals = np.array([sum((d["responses"][(s, c)][q]["validation"].get("parsed") or {}).get("answer_status") == st for q in d["qids"][s])
                         for s in ("dev", "test") for c in conds])
        axes[0].bar(range(8), vals, bottom=bottom, color=scol[st], label=st)
        bottom += vals
    axes[0].set_xticks(range(8), labs, fontsize=7.5)
    axes[0].set_ylabel("Questions")
    axes[0].set_title("Self-reported answer status")
    axes[0].yaxis.set_major_locator(plt.MaxNLocator(integer=True))
    axes[0].legend(fontsize=8, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.18))
    lens = [[d["responses"][(s, c)][q]["validation"].get("word_count") or 0 for q in d["qids"][s]] for s in ("dev", "test") for c in conds]
    bp = axes[1].boxplot(lens, patch_artist=True, widths=0.55, medianprops={"color": INK})
    for b, c in zip(bp["boxes"], conds * 2):
        b.set_facecolor(COLORS[c])
        b.set_alpha(0.6)
    axes[1].set_xticks(range(1, 9), labs, fontsize=7.5)
    axes[1].set_ylabel("Words (answer + limitation)")
    axes[1].set_title("Answer length")
    fig.suptitle("How the model answered: without retrieval it abstains on most questions; RAG answers are short and similar in length",
                 fontweight="bold", y=1.04)
    save(fig, "fig15_status_length")


def fig_tokens_latency(d):
    fig, axes = plt.subplots(1, 2, figsize=(10.8, 3.6))
    for c in ("B", "NR", "E1", "E2"):
        xs, ys = [], []
        for split in ("dev", "test"):
            for r in d["responses"][(split, c)].values():
                if r.get("cache_hit"):
                    continue
                a = r["attempts"][r["selected_attempt"]]
                if a.get("usage"):
                    xs.append(a["usage"]["prompt"])
                    ys.append(a["latency_s"])
        axes[0].scatter(xs, ys, s=18, color=COLORS[c], alpha=0.75, label=c)
    axes[0].set_xlabel("Prompt tokens (reported by the API)")
    axes[0].set_ylabel("Latency (s)")
    axes[0].legend(fontsize=8)
    axes[0].set_title("Prompt size vs latency (every new request)")
    conds = ["B", "NR", "E1", "E2"]
    toks = []
    for c in conds:
        rs = [d["responses"][("test", c)][q] for q in d["qids"]["test"]]
        toks.append(sum((r["attempts"][r["selected_attempt"]].get("usage") or {}).get("prompt", 0) for r in rs) / len(rs))
    axes[1].bar(range(4), toks, color=[COLORS[c] for c in conds])
    axes[1].set_xticks(range(4), conds)
    for i, (tk, c) in enumerate(zip(toks, conds)):
        axes[1].text(i, tk, f"{tk:.0f} tokens\nA {num(d['means']['test'][c]['A'])}", ha="center", va="bottom", fontsize=8)
    axes[1].set_ylim(0, max(toks) * 1.32)
    axes[1].set_title("Test: mean prompt tokens per question, with A")
    fig.suptitle("Cost side: latency is flat around 1–2 s; E2 is a third cheaper per question but scores lower", fontweight="bold", y=1.04)
    save(fig, "fig16_tokens_latency")


def signed(x):
    s = f"{abs(x):.3f}"
    s = s[:-1] if s.endswith("0") else s
    return ("−" if x < 0 else "+") + s


def bootstrap_paired(d, a, b, n_boot=10000, seed=42):
    import random
    rows, qids = d["test_rows"], d["qids"]["test"]
    dl = [val(rows[(a, q)], "A") - val(rows[(b, q)], "A") for q in qids]
    rng = random.Random(seed)
    boots = sorted(sum(dl[rng.randrange(len(dl))] for _ in dl) / len(dl) for _ in range(n_boot))
    return dl, boots


def fig_bootstrap(d):
    import numpy as np
    fig, ax = plt.subplots(figsize=(8.2, 3.6))
    summary = {}
    for (a, b), col in ((("E1", "B"), "#E69F00"), (("E2", "B"), "#CC79A7"), (("B", "NR"), "#0072B2")):
        dl, boots = bootstrap_paired(d, a, b)
        lo, hi = boots[int(0.025 * len(boots))], boots[int(0.975 * len(boots)) - 1]
        summary[f"{a}-{b}"] = {"observed": sum(dl) / len(dl), "p2.5": lo, "p97.5": hi, "share_above_0": sum(x > 0 for x in boots) / len(boots),
                               "share_below_0": sum(x < 0 for x in boots) / len(boots), "n_boot": len(boots), "seed": 42}
        ax.hist(boots, bins=np.arange(-0.45, 1.05, 0.025), color=col, alpha=0.6,
                label=f"{a} − {b}: observed {'+' if sum(dl) >= 0 else '−'}{num(abs(sum(dl) / len(dl)))}, 2.5–97.5%: [{signed(lo)}, {signed(hi)}]")
    ax.axvline(0, color=INK, lw=1)
    ax.set_xlabel("Mean paired ΔA when the 20 test questions are resampled with replacement (10,000 draws)")
    ax.set_ylabel("Draws")
    ax.legend(fontsize=8, loc="upper center", frameon=True, framealpha=1, edgecolor=GRID)
    ax.set_ylim(0, ax.get_ylim()[1] * 1.35)
    ax.set_title("EXPLORATORY (not in the pre-registered spec): bootstrap of paired ΔA on the test set")
    save(fig, "fig17_bootstrap_exploratory")
    (ROOT / "analysis/exploratory_bootstrap.json").write_text(json.dumps(
        {"note": "Exploratory question-level bootstrap of paired A differences on the 20 test questions; not part of the pre-registered "
                 "metric spec (which reports no confidence intervals). Percentile ranges describe resampling variability only.",
         "comparisons": summary}, indent=2) + "\n")


def main():
    if "--refresh-chronology" in sys.argv:
        refresh_chronology()
    d = data()
    fig_answer_scores(d)
    fig_metric_profile(d)
    fig_paired_deltas(d)
    fig_categories(d)
    fig_behaviour(d)
    fig_identity(d)
    fig_corpus()
    fig_timeline()
    fig_pipeline()
    fig_paired_outcomes(d)
    fig_dev_to_test(d)
    fig_packet_composition(d)
    fig_anchor_diagnostic(d)
    fig_citation_behaviour(d)
    fig_status_length(d)
    fig_tokens_latency(d)
    fig_bootstrap(d)
    print("wrote", ", ".join(sorted(p.name for p in OUT.glob("*.svg"))))


if __name__ == "__main__":
    main()
