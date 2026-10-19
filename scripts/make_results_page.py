"""Build results/index.html: a single self-contained results page (inline SVG figures, no external assets).

Every number is read from the saved summaries (analysis/development_summary.json, the E1/E2
comparison files and runs/final_test/final_test_summary.json), and the figures are read from
figures/*.svg. Run scripts/make_figures.py first.

    uv run python scripts/make_results_page.py
"""

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/index.html"


def load(p):
    return json.loads((ROOT / p).read_text())


def svg(name):
    s = (ROOT / "figures" / f"{name}.svg").read_text(encoding="utf-8")
    s = re.sub(r"<\?xml[^>]*\?>\s*", "", s)
    s = re.sub(r"<!DOCTYPE[^>]*>\s*", "", s)
    return re.sub(r'<svg ', '<svg role="img" preserveAspectRatio="xMidYMid meet" ', s, count=1)


def num(v, d=2):
    return "–" if v is None else (f"{v:.3f}" if abs(round(v, 2) - v) > 1e-9 else f"{v:.{d}f}")


def num2(v):
    return "–" if v is None else f"{v:.2f}"


def sign(v):
    return f"{v:+.3f}" if abs(round(v, 2) - v) > 1e-9 else f"{v:+.2f}"


def main():
    dev, e1, e2, test = (load("analysis/development_summary.json"), load("runs/e1_product_coherent_dev/comparison_with_B.json"),
                         load("runs/e2_distractor_removal_dev/comparison_with_B.json"), load("runs/final_test/final_test_summary.json"))
    tc, tp = test["conditions"], test["paired"]
    bs = load("analysis/exploratory_bootstrap.json")["comparisons"]  # written by scripts/make_figures.py
    m = lambda c, k: tc[c][k]["mean"]
    stats = [
        (num(m("B", "A"), 3), "Test answer score, dense RAG (B)", f"no retrieval: {num(m('NR', 'A'))}; paired {sign(tp['B-NR']['mean_delta'])}, "
         f"{tp['B-NR']['win']}/{tp['B-NR']['tie']}/{tp['B-NR']['loss']} win/tie/loss"),
        (num(m("E1", "A")), "Test answer score, selected approach (E1)", f"E1 − B {sign(tp['E1-B']['mean_delta'])} "
         f"({tp['E1-B']['win']}/{tp['E1-B']['tie']}/{tp['E1-B']['loss']}); not an improvement"),
        (f"{num2(m('B', 'H'))} → {num2(m('E1', 'H'))}", "Evidence coverage H@5, B → E1 (test)", f"grounding G {num2(m('B', 'G'))} → {num2(m('E1', 'G'))}"),
        (f"{len(tc['B']['wrong_identity_answers'])} → {len(tc['E1']['wrong_identity_answers'])}", "Wrong-identity answers, B → E1 (test)",
         f"dev: {len(e1['wrong_identity_answers']['B'])} → {len(e1['wrong_identity_answers']['E1'])}"),
        (f"{len(tc['E1']['anchor_wrong'])}/20", "E1 anchor product wrong (test)", "the method's main failure mode; 1/10 on dev"),
    ]
    rows = [("A (answer)", "A"), ("H@5 (evidence in selected 5)", "H"), ("D (evidence delivered)", "D"), ("G (grounding)", "G"),
            ("V (label validity)", "V"), ("CC (citation coverage)", "CC"), ("CP (citation precision)", "CP")]
    fmt = lambda k, v: num(v) if k == "A" else num2(v)
    table = "".join(f"<tr><td>{lab}</td>" + "".join(f"<td>{fmt(k, tc[c][k]['mean']) if k in tc[c] else 'n/a'}</td>" for c in ("B", "NR", "E1", "E2")) + "</tr>"
                    for lab, k in rows)
    beh = lambda c, k: f"{tc[c]['behavior'][k]['events']}/{tc[c]['behavior'][k]['n_scored']}"
    table += "".join(f"<tr><td>{lab}</td>" + "".join(f"<td>{beh(c, k)}</td>" for c in ("B", "NR", "E1", "E2")) + "</tr>"
                     for lab, k in (("CAR (correct abstention)", "CAR"), ("FA-corpus (fact withheld)", "FA_corpus"), ("UAR (target asserted)", "UAR")))
    table += "<tr><td>Wrong-identity answers</td>" + "".join(f"<td>{len(tc[c]['wrong_identity_answers'])}</td>" for c in ("B", "NR", "E1", "E2")) + "</tr>"
    paired = "".join(f"<tr><td>{k.replace('-', ' − ')}</td><td>{sign(p['mean_delta'])}</td><td>{p['win']} / {p['tie']} / {p['loss']}</td>"
                     f"<td>{html.escape(', '.join(p['regressions']) or '—')}</td><td>[{num(p['leave_one_out_range'][0])}, {num(p['leave_one_out_range'][1])}]</td></tr>"
                     for k, p in tp.items())
    devrow = (f"<tr><td>Dev (10)</td><td>{num(dev['conditions']['B']['A']['mean'])}</td><td>{num(dev['conditions']['NR']['A']['mean'])}</td>"
              f"<td>{num(e1['variant_means']['A']['mean'])}</td><td>{num(e2['variant_means']['A']['mean'])}</td></tr>")
    testrow = "<tr><td>Test (20)</td>" + "".join(f"<td>{num(m(c, 'A'))}</td>" for c in ("B", "NR", "E1", "E2")) + "</tr>"
    cards = "".join(f'<div class="stat"><div class="v">{html.escape(v)}</div><div class="k">{html.escape(k)}</div><div class="s">{html.escape(s)}</div></div>'
                    for v, k, s in stats)
    fig = lambda name, cap, cls="": f'<figure class="{cls}">{svg(name)}<figcaption>{cap}</figcaption></figure>' if cls else \
        f'<figure>{svg(name)}<figcaption>{cap}</figcaption></figure>'
    page = TEMPLATE.format(cards=cards, table=table, paired=paired, devrow=devrow, testrow=testrow,
                           f9=fig("fig9_pipeline", "The pipeline. The experiments change only the selection step."),
                           f1=fig("fig1_answer_scores", "Answer score A by condition on dev and on the held-out test, with paired differences."),
                           f2=fig("fig2_metric_profile", "Retrieval, answer and grounding metrics for the three RAG conditions."),
                           f3=fig("fig3_paired_deltas", "Per-question paired ΔA. Every non-zero cell is one question changing by a half or a whole point."),
                           f4=fig("fig4_category_A", "Answer score by category (small n per category)."),
                           f5=fig("fig5_behaviour", "Abstention behaviour on the test set (events / scored questions)."),
                           f6=fig("fig6_identity", "The weakness: where identity is lost (dev), wrong-identity answers, and how often E1's anchor was wrong."),
                           f7=fig("fig7_corpus", "Corpus: why review-level sampling, review depth per product, and the chunk mix (including the 2,524 title-less metadata chunks behind H1)."),
                           f8=fig("fig8_timeline", "Decision chronology from git and the run manifests. Each registration was committed before the run it describes."),
                           f10=fig("fig10_paired_outcomes", "Paired win / tie / loss on A for each comparison, dev and test. The mean Δ is the paired difference in A."),
                           f11=fig("fig11_dev_to_test", "Dev (hollow) → test (filled) for each condition. E1's gains in H@5 and G held on test; its gain in A did not."),
                           f12=fig("fig12_packet_composition", "What each RAG condition selected and sent: the asked product's share of the 5 selected chunks, "
                                   "groups packed, estimated evidence tokens and distinct products per packet."),
                           f13=fig("fig13_anchor_diagnostic", "E1's anchor rule on all 30 questions. The anchor was another product only when the asked product "
                                   "had 1–2 of the 10 candidates (4 cases: 3 test, 1 dev).", "narrow"),
                           f14=fig("fig14_citation_behaviour", "Citation behaviour from the validator. The lower CC of E2 (dev) and E1 (test) coincides with more "
                                   "answers that carry no inline [S] label."),
                           f15=fig("fig15_status_length", "Self-reported answer status and answer length per condition."),
                           f16=fig("fig16_tokens_latency", "Cost: prompt tokens and latency of every new API request (cache hits excluded), and the mean test "
                                   "prompt size per question."),
                           f17=fig("fig17_bootstrap_exploratory", "Exploratory, not pre-registered: bootstrap of the paired test ΔA (20 questions resampled with "
                                   f"replacement, 10,000 draws, seed 42). E1 − B: {sign(bs['E1-B']['observed'])}, 2.5–97.5% "
                                   f"[{sign(bs['E1-B']['p2.5'])}, {sign(bs['E1-B']['p97.5'])}]; B − NR: {sign(bs['B-NR']['observed'])} "
                                   f"[{sign(bs['B-NR']['p2.5'])}, {sign(bs['B-NR']['p97.5'])}]."))
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(page, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size // 1024} KB)")


TEMPLATE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>RAG Investigation Results</title>
<style>
:root{{--bg:#f6f7f9;--card:#ffffff;--ink:#1f2328;--muted:#59636e;--line:#d8dee4;--accent:#0072B2;--accent2:#E69F00;--good:#1a7f37;--bad:#b42318}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#0d1117;--card:#161b22;--ink:#e6edf3;--muted:#9198a1;--line:#30363d;--accent:#58a6ff;--accent2:#f0b429;--good:#3fb950;--bad:#f85149}}}}
:root[data-theme="dark"]{{--bg:#0d1117;--card:#161b22;--ink:#e6edf3;--muted:#9198a1;--line:#30363d;--accent:#58a6ff;--accent2:#f0b429;--good:#3fb950;--bad:#f85149}}
*{{box-sizing:border-box}}html{{scroll-behavior:smooth}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}}
header{{background:var(--card);border-bottom:1px solid var(--line)}}
.wrap{{max-width:1080px;margin:0 auto;padding:0 16px}}
header .wrap{{padding-top:28px;padding-bottom:22px}}
h1{{font-size:26px;line-height:1.25;margin:0 0 8px}}h2{{font-size:20px;margin:40px 0 12px}}h3{{font-size:16px;margin:22px 0 6px}}
.lead{{color:var(--muted);max-width:820px;margin:0}}
nav{{position:sticky;top:0;z-index:5;background:var(--card);border-bottom:1px solid var(--line)}}
nav .wrap{{display:flex;gap:16px;overflow-x:auto;padding-top:10px;padding-bottom:10px;white-space:nowrap}}
nav a{{color:var(--muted);text-decoration:none;font-size:14px}}nav a:hover{{color:var(--accent)}}
.stats{{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin-top:22px}}
.stat{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px}}
.stat .v{{font-size:24px;font-weight:700;color:var(--accent)}}.stat .k{{font-size:13px;font-weight:600;margin-top:2px}}.stat .s{{font-size:12px;color:var(--muted);margin-top:4px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 18px;margin:14px 0}}
figure{{margin:16px 0;background:#fff;border:1px solid var(--line);border-radius:10px;padding:12px;overflow:hidden}}
figure svg{{width:100%;height:auto;display:block}}figure.narrow svg{{max-width:680px;margin:0 auto}}
figcaption{{color:#59636e;font-size:13px;margin-top:6px}}
.tablewrap{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}}
th,td{{border-bottom:1px solid var(--line);padding:7px 10px;text-align:right}}th:first-child,td:first-child{{text-align:left}}
th{{color:var(--muted);font-weight:600}}
.callout{{border-left:4px solid var(--accent2);padding:10px 14px;background:var(--card);border-radius:0 8px 8px 0;margin:14px 0}}
.grid2{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px}}
a{{color:var(--accent)}}code{{font-size:13px}}footer{{color:var(--muted);font-size:13px;padding:30px 0 50px}}
.tag{{display:inline-block;font-size:12px;border:1px solid var(--line);border-radius:999px;padding:1px 8px;margin-right:6px;color:var(--muted)}}
</style></head>
<body>
<header><div class="wrap">
<div><span class="tag">AIMultiple assessment</span><span class="tag">Amazon Reviews 2023 · Health &amp; Personal Care</span></div>
<h1>Build and investigate a RAG system: a product-identity weakness, two experiments and a held-out test</h1>
<p class="lead">Dense RAG over 25,000 reviews and 11,794 products (BGE-base, LanceDB exact search, gemini-3.5-flash-lite), compared with
the same model without retrieval. Every number on this page is read from the saved run records; nothing here required a new model call.</p>
<div class="stats">{cards}</div>
</div></header>
<nav><div class="wrap"><a href="#result">Result</a><a href="#weakness">Weakness</a><a href="#experiments">Experiments</a><a href="#test">Final test</a>
<a href="#deeper">Deeper analysis</a><a href="#cases">Cases</a><a href="#next">Next</a><a href="#process">Process</a><a href="#files">Files</a></div></nav>
<main class="wrap">

<h2 id="result">The result in one paragraph</h2>
<div class="card">Retrieval is what makes the system work: on the 20 held-out questions the no-retrieval baseline scores 0.00 and dense RAG 0.875.
The weakness worth investigating was <b>product identity</b>. On dev, every lost answer point came from evidence that was not tied to the asked
product. A pre-registered, gold-free <b>product-coherent selector</b> (E1) fixed this on dev, and a follow-up check (E2) separated the identity gain
(from removing other-product distractors) from the coverage gain (from adding the asked product's lower-ranked evidence). On the held-out test,
E1 raised evidence coverage and grounding and reduced wrong-identity answers, but <b>did not improve answer quality</b>: A was −0.025, a net
half-point over 20 questions (1 win, 2 losses). Its anchor heuristic picked the wrong product in 3 of 20 questions. This is a neutral-to-negative result for the
intervention and a clear one for the diagnosis.</div>
{f9}
{f1}
<div class="tablewrap card"><table><thead><tr><th>Answer score A</th><th>B</th><th>NR</th><th>E1</th><th>E2</th></tr></thead><tbody>{devrow}{testrow}</tbody></table></div>

<h2 id="weakness">The weakness: product identity is lost across the pipeline</h2>
<p>Read from the saved dev traces, with no new calls. The 1.5 answer points that RAG lost on dev all come from three questions, each failing at a
different stage. Counterexamples: all 10 packets contained other products' sources, and 8 answers kept products apart.</p>
{f6}
<div class="grid2">
<div class="card"><h3>Four hypotheses (registered before any intervention)</h3>
<b>H1 representation</b>: title-less metadata chunks are unreachable (2,524 chunks).<br>
<b>H2 selection</b>: distance-only top-5 is product-incoherent. <i>Selected.</i><br>
<b>H3 presentation</b>: a review's product is shown only through an ID and a separate title block.<br>
<b>H4 instruction</b>: no identity check in the prompt.</div>
<div class="card"><h3>Why H2</h3>It is the only hypothesis whose traces cover both the retrieval side (gold at rank 8) and the generation side
(misattributions), and it needs no re-embedding. H1 had one case that E1 could not reach. H3 and H4 address generation only, and the same format
and prompt worked in 8 of 10 answers.</div></div>

<h2 id="experiments">Experiments on dev</h2>
<div class="grid2">
<div class="card"><h3>E1 — product-coherent selection</h3>The anchor is the product with the most of the 10 candidates. Its chunks fill the
5 slots first; everything else is unchanged. Dev: A 0.85 → 0.90, H@5 0.78 → 0.89, wrong-identity answers 2 → 0. A new scope error in a fresh
sample tripped a registered regression trigger, so the branch was recorded as <i>degrades / mixed gain</i>.</div>
<div class="card"><h3>E2 — distractor removal (the rival)</h3>Keep B's nearest 5, drop the other products' chunks, and add nothing. Every
registered prediction held: both misattributions vanished, q-74fe36fc stayed at 0.5 (its gold was not added), and the other questions were
unchanged. Identity comes from removing distractors; coverage needs the added evidence.</div></div>
{f2}

<h2 id="test">Final test (20 held-out questions, run once, no tuning afterwards)</h2>
<div class="tablewrap card"><table><thead><tr><th>Metric (test)</th><th>B</th><th>NR</th><th>E1 (selected)</th><th>E2</th></tr></thead><tbody>{table}</tbody></table></div>
<div class="tablewrap card"><table><thead><tr><th>Paired A</th><th>Mean Δ</th><th>Win / tie / loss</th><th>Regressions</th><th>Leave-one-out</th></tr></thead><tbody>{paired}</tbody></table></div>
{f3}
{f4}
{f5}

<h2 id="deeper">Deeper analysis</h2>
<p>The same saved runs, compared from more directions: per-question outcomes, dev versus test, what each selector actually sent, why the anchor
fails, how the model cited and answered, and what each condition cost. No new model calls.</p>
{f10}
{f11}
{f12}
{f13}
{f14}
{f15}
{f16}
<div class="callout"><b>Exploratory, outside the pre-registered metric spec.</b> The spec reports no confidence intervals. The bootstrap below
was added afterwards to show how much a 20-question mean can move. It treats the test questions as a sample from a wider population, which the
purposive design does not guarantee, so the ranges describe resampling variability only. Numbers: <code>analysis/exploratory_bootstrap.json</code>.</div>
{f17}

<h2 id="cases">Three cases</h2>
<div class="grid2">
<div class="card"><h3>q-b1fa0d3b — the mechanism works</h3>B mixed in another product's complaint ("spring is too soft for a big boy") and
missed the second review. E1's anchor replaced it with the asked product's second review: both facts answered; A 0.5 → 1, H@5 0 → 1,
G 0.5 → 1.</div>
<div class="card"><h3>q-36a66ed7 — the metric rewards a lucky error</h3>No condition retrieved the asked curler's only review. B attributed
another curler's review, whose content happened to match, and scored 0.5. E1 correctly said that no review of this product was supplied, and
scored 0. E2 misattributed and invented a claim, scoring 0.</div>
<div class="card"><h3>q-02782835 — the anchor fails</h3>Another balloon set had more candidates and became the anchor. E1 still answered,
because the gold entered through a fill slot. E2 dropped the gold and abstained: A 1 → 0. Counting chunks is a weak signal of which product the
question is about.</div></div>
<div class="callout"><b>What this can and cannot establish.</b> It can establish that retrieval is essential here, that the dev losses were
identity failures, and that removing distractors and adding same-product evidence act as predicted on these questions. It cannot establish that
product-coherent selection improves answer quality in general: the sets are small and purposive, each condition was sampled once, and the test
difference is a net half-point.</div>

<h2 id="next">Next experiment (proposed, not run)</h2>
<div class="card"><b>Oracle-anchor diagnostic.</b> Compare frozen E1 with the same E1 whose anchor is replaced by the annotated target product,
on 8 new product-disjoint questions (4 where E1's anchor is wrong, 4 controls), with 3 fresh responses per condition (48 calls). The primary
endpoint is the share of required facts answered correctly for the target and supported by delivered target evidence. A post-hoc look at the
saved traces is the reason for an added offline pre-check: in all 4 observed wrong-anchor cases, the correct anchor would select exactly B's
5 nearest. Where the count rule fails, the asked product is under-represented, so a correct anchor mostly undoes E1's harm. The experiment
separates that path from the "more same-product evidence" path. Details are in REPORT §17.</div>

<h2 id="process">Process and integrity</h2>
{f8}
{f7}
<div class="card">Two-pass judgements: Claude's first pass and the user's second review. Every disagreement was resolved against the source and
kept on record (old and new labels). The metric validity suite passes 31/31, with 8/8 adapter checks. Scores recompute byte-identically from the
included evidence snapshot, with no corpus download. The wall-clock time was about 13 hours against an 8-hour budget. The work was AI-assisted,
as disclosed in the report.</div>

<h2 id="files">Files</h2>
<div class="card"><a href="../REPORT.md">REPORT.md</a> — full methods, results, uncertainty and limitations ·
<a href="../RESEARCH_LOG.md">RESEARCH_LOG.md</a> — sources, hypotheses, predictions, decision chronology ·
<a href="../analysis/stage8_hypotheses_e1_preregistration.md">pre-registration</a> ·
<a href="../analysis/final_test_protocol.md">final test protocol</a> ·
<a href="../docs/DECISIONS.md">decision records</a> · <a href="../README.md">README (reproduction)</a></div>
</main>
<footer><div class="wrap">Generated by <code>scripts/make_results_page.py</code> from saved summaries and <code>figures/*.svg</code>
(<code>scripts/make_figures.py</code>).</div></footer>
</body></html>
"""

if __name__ == "__main__":
    main()
