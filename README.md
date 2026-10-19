# Build and Investigate a RAG System — Amazon Health & Personal Care

An AIMultiple assessment. This project builds a dense RAG pipeline over 25,000 Amazon reviews and
11,794 products and compares it with the same model running without retrieval. It finds one
weakness, that **product identity gets lost across the pipeline**, and tests one pre-registered
explanation for it in two connected experiments. The selected approach is then evaluated once on
20 held-out questions.

**In short:** retrieval is what makes the system work (test answer score 0.875 against 0.00
without retrieval). The product-coherent selector improved evidence coverage and grounding, and it
cut wrong-identity answers. It **did not improve answer quality on the held-out test** (−0.025,
a net half-point over 20 questions: 1 win, 2 losses). Neutral and negative results are reported as measured.

## Results at a glance (test: 20 held-out questions, run once)

| | B: dense RAG | NR: no retrieval | **E1: product-coherent (selected)** | E2: distractor removal |
|---|---|---|---|---|
| Answer score A | **0.875** | 0.00 | 0.85 | 0.80 |
| Evidence in the selected 5 (H@5) | 0.82 | n/a | **0.88** | 0.76 |
| Grounding G | 0.91 | n/a | **0.97** | 0.95 |
| Answers with a wrong-identity claim | 2 | 0 | 1 | 1 |
| Correct abstentions (insufficient questions) | 3/3 | 0/3 | 2/3 | 3/3 |

A is 0, 0.5 or 1 per question. H@5 is the share of required evidence that made it into the 5
selected chunks. G is the share of answer claims that the delivered sources support.

## The project in figures

### 1. The system

Reviews and product metadata are chunked, each review chunk carries its product title, and
everything is embedded with BGE-base and searched exactly in LanceDB. The 10 nearest candidates are
cut to 5, packed as whole groups and sent to `gemini-3.5-flash-lite`. The no-retrieval baseline
asks the same model without the packet. **The experiments change only the selection step.**

![Pipeline: documents, BGE embedding, LanceDB exact search, selection, packing and generation](figures/fig9_pipeline.svg)

### 2. Retrieval makes the system work

Without retrieval the model scores 0.15 on dev and 0.00 on test, because it abstains on most
questions (8 of 10 and 15 of 20). Dense RAG scores 0.85 and 0.875. The second figure counts the
outcome of each question: RAG beats no retrieval on all 20 test questions, while E1 against B is
almost all ties.

![Answer score A by condition on dev and test](figures/fig1_answer_scores.svg)

![Paired win / tie / loss counts on A for each comparison](figures/fig10_paired_outcomes.svg)

### 3. The weakness: product identity is lost

The dev diagnosis used only recorded traces. Every answer point that RAG lost on dev came from
three questions, and each failed at a different stage: a metadata chunk with no product title was
never retrieved, the right review sat at rank 8 behind a look-alike product, and a review of
another product was attributed to the asked one.

![Where identity is lost on dev, wrong-identity answers, and E1's anchor accuracy](figures/fig6_identity.svg)

### 4. Two experiments: add the right evidence, or only remove the wrong one?

**E1** picks an "anchor" product, the one with the most of the 10 candidates, and fills the 5 slots
with its chunks first. **E2** keeps B's 5 nearest and only drops other products' chunks. The figure
shows what each one actually sent. E2's packets are almost product-pure, but they carry about half
the evidence. E1 keeps B's packet size. On dev, E2 showed that removing distractors explains the
identity gain, while the coverage gain needs E1's added evidence.

![Packet composition: asked-product share, groups packed, evidence tokens and distinct products per packet](figures/fig12_packet_composition.svg)

### 5. The held-out test: the mechanism carried over, the answer gain did not

Hollow dots are dev, filled dots are test. E1's gains in evidence coverage (H@5 0.82 → 0.88) and
grounding (G 0.91 → 0.97) repeated on unseen questions. Its gain in answer score did not: 0.85
against B's 0.875, with 1 win, 17 ties and 2 losses.

![Dev to test for each condition on A, H@5 and G](figures/fig11_dev_to_test.svg)

### 6. Why: the anchor rule fails in a predictable place

Across all 30 questions, E1's anchor was the wrong product only when the asked product had just
1 or 2 of the 10 candidates. That happened in 4 questions, and both E1 test losses are among them.
The proposed next experiment, an oracle-anchor diagnostic described in
[REPORT §17](REPORT.md#17-next-experiment), starts from this pattern.

![E1 anchor diagnostic: asked product's candidates against the anchor product's candidates](figures/fig13_anchor_diagnostic.svg)

### 7. How sure we can be (exploratory)

The pre-registered analysis reports no confidence intervals. This bootstrap was added afterwards,
during packaging, to show how far a 20-question mean can move. The E1 − B range [−0.10, +0.05]
spans zero, while B − NR [+0.775, +0.95] is far from it. The questions were chosen purposively, so
these ranges describe resampling variability only.

![Exploratory bootstrap of the paired test differences in A](figures/fig17_bootstrap_exploratory.svg)

<details><summary><b>Nine more figures</b> (metrics, categories, behaviour, citations, cost, corpus, chronology)</summary>

**Metric profile.** H@5, D, A, G, CC and CP for the three RAG conditions on dev and test.

![Retrieval, answer and grounding metrics for B, E1 and E2 on dev and test](figures/fig2_metric_profile.svg)

**Per-question paired differences.** Every coloured cell is one question that moved by half a
point or a full point.

![Per-question paired differences in A on dev and test](figures/fig3_paired_deltas.svg)

**Answer score by category.** With 2 questions per category on dev and 3–6 on test, these are
descriptive only.

![Answer score by category on dev and test](figures/fig4_category_A.svg)

**Abstention behaviour on test.** B and E2 abstain correctly on all 3 insufficient questions and
E1 on 2. Without retrieval, the model withholds a known fact on 16 of the 17
questions that have one.

![Abstention behaviour on the test set](figures/fig5_behaviour.svg)

**Answer status and length.** Without retrieval the model mostly abstains. RAG answers are short,
with a median of about 30 words.

![Self-reported answer status and answer length per condition](figures/fig15_status_length.svg)

**Citation behaviour.** Citation coverage (CC) is lowest where more answers carry no inline `[S]`
label: E2 on dev and E1 on test.

![Citation behaviour: answers with no inline label and citation-list mismatches](figures/fig14_citation_behaviour.svg)

**Cost.** Latency stays around 1–2 s whatever the prompt size. E2's test prompts are about a third
smaller, at a lower answer score.

![Prompt tokens against latency, and mean test prompt tokens per question](figures/fig16_tokens_latency.svg)

**Corpus.** Why reviews were sampled at review level, how many reviews each product has, and the
chunk mix. The 2,524 metadata chunks without a product title are behind hypothesis H1.

![Corpus: sampling comparison, reviews per product, and the chunk mix](figures/fig7_corpus.svg)

**Decision chronology.** Commits and runs from git and the run manifests. Every registration was
committed before the run it describes.

![Decision chronology: each registration commit precedes the run it describes](figures/fig8_timeline.svg)

</details>

## Start here (for reviewers)

| Document | What it contains |
|---|---|
| [REPORT.md](REPORT.md) | Methods, architectural choices, leakage control, metric validity, results (overall and per category), three cases, alternative explanations, uncertainty, hardware and runtime, API call counts, incomplete work |
| [results/index.html](results/index.html) | A one-page visual summary with all figures and tables. Download the repository and open the file in a browser; GitHub shows only its source. |
| [RESEARCH_LOG.md](RESEARCH_LOG.md) | Chronology: source links, hypotheses, selection rationale, predictions, experimental decisions |
| [analysis/stage8_hypotheses_e1_preregistration.md](analysis/stage8_hypotheses_e1_preregistration.md) | Trace diagnosis, four hypothesis cards, the E1 pre-registration and the E2 registration, all committed before the runs |
| [analysis/final_test_protocol.md](analysis/final_test_protocol.md) | The test protocol, committed before any test retrieval |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Every decision with its rationale; [docs/](docs/) also holds the stage research reports (GPT 6, Turkish) |
| `git-history.bundle` (ZIP only) | The full git history, so the commit order can be checked without the repository: `git clone git-history.bundle history` |

## Quickstart

Requires [uv](https://docs.astral.sh/uv/). It fetches Python 3.12 if needed. On Linux the lockfile
installs CPU-only torch wheels.

**1. Recompute every reported metric. No download and no API key needed (about a minute).**
The repository includes an evidence snapshot of the 406 records the evaluation uses, so scoring
does not need the corpus.

```bash
uv sync --locked
uv run python scripts/check_reproduction.py           # re-runs the validity suite and all scoring; expect "11/11 files identical"
uv run python scripts/make_figures.py && uv run python scripts/make_results_page.py   # figures/ and results/index.html
```

`check_reproduction.py` hashes the reported score files, runs the commands below, and compares the
hashes. It needs neither git nor data. The individual commands are:

```bash
uv run python scripts/run_sanity_checks.py            # metric validity suite: 31/31 cases, 8/8 adapter checks
uv run python -m rag_assessment.baseline score        # dev B / NR   -> analysis/development_summary.json
uv run python -m rag_assessment.experiments score E1  # dev E1 vs B  -> runs/e1_product_coherent_dev/comparison_with_B.json
uv run python -m rag_assessment.experiments score E2  # dev E2 vs B  -> runs/e2_distractor_removal_dev/comparison_with_B.json
uv run python -m rag_assessment.final_test score      # test         -> runs/final_test/final_test_summary.json
```

**2. Rebuild the corpus and the index from the source data. No API key needed.**

```bash
uv run python scripts/download_data.py      # ~93 MB into data/raw/; SHA-256 checked against manifests/raw_sources.json
uv run python -m rag_assessment.corpus      # corpus-v1; the fingerprint must equal manifests/corpus_manifest.json
uv run python -m rag_assessment.documents   # documents and chunks; hashes in manifests/documents_manifest.json
uv run python -m rag_assessment.index       # BGE embeddings + LanceDB table; hashes in manifests/index_manifest.json
uv run python scripts/selftest_baseline.py  # offline end-to-end self-test (fake generator, no API calls)
```

Once `data/` exists, scoring reads the full corpus instead of the snapshot; both give byte-identical
results.

**3. Re-run model calls (needs a Gemini API key).**
These commands make API calls, and fresh samples can differ from the saved ones. The saved runs are
the ones reported. **The runners write over the saved run files** (`runs/…`), so run them in a
scratch copy (or, in a git clone, restore the originals afterwards with `git restore runs/`).

```bash
cp .env.example .env                        # then set GEMINI_API_KEY (Gemini API free tier)
uv run python -m rag_assessment.baseline run --execute        # dev baseline, 20 calls
uv run python -m rag_assessment.experiments run E1 --execute  # E1 on dev (RAG only; identical requests are reused from cache)
uv run python -m rag_assessment.final_test run --execute      # the held-out test (already run once; reported as is)
```

## Repository map

| Path | Contents |
|---|---|
| `src/rag_assessment/` | The pipeline. `corpus` (sampling, normalisation, masking), `documents` (chunking), `index` (BGE + LanceDB), `retrieval` (search, selection rules, packing), `generation` (Gemini, prompts, validator), `evalset` (evaluation set build and review ingest), `scoring` (metrics), `baseline`, `experiments`, `final_test` (runners) |
| `configs/` | `baseline.toml` and the two experiment variants, which differ only in `retrieval.selection` |
| `evaluation/` | eval-v1 questions (dev/test), evidence annotations, annotation guidelines, metric spec, judgement rubric, sanity cases, the blind-review results, and `evidence_snapshot/` |
| `runs/` | Every model run: retrieval traces, exact packets, responses with all attempts, run manifests, judgements, second-review exports, per-question scores. `api_ledger.jsonl` logs every API call. |
| `analysis/` | Dev summaries and judgement sheets, the pre-registrations, the final test protocol, `chronology.json`, the exploratory bootstrap |
| `figures/`, `results/` | The 17 generated figures (SVG/PNG) and the single-file results page |
| `manifests/` | Raw-source hashes, corpus/document/index manifests, sampling comparison, embedding pilot |
| `scripts/` | Data download, sanity checks, self-test, review pages, evidence snapshot, figures, results page, diagnostics |
| `docs/` | Decision records, data policy, stage research reports |

## More commands

<details><summary>Evaluation set, judgements and review pages</summary>

```bash
uv run python -m rag_assessment.evalset plan                 # split + slot reservations (source properties only)
uv run python -m rag_assessment.evalset dossier B0C9FZ39BL   # every canonical source of a product
uv run python -m rag_assessment.evalset build                # evaluation/drafts.json -> canonical files + automatic checks
uv run python scripts/make_blind_review.py                   # blind second-pass page for the gold
uv run python -m rag_assessment.evalset ingest ~/Downloads/blind_review_results.json
uv run python -m rag_assessment.baseline sheets              # judgement views (conditions masked) + template
uv run python scripts/make_second_review.py [E1|E2|final]    # second-review page for model-answer judgements
uv run python -m rag_assessment.baseline review <export.json> [judgments.jsonl]
uv run python -m rag_assessment.experiments sheets E1        # variant judgement views; rows identical to B are copied
uv run python -m rag_assessment.final_test sheets            # final-test judgement views
uv run python scripts/make_evidence_snapshot.py              # rebuild evaluation/evidence_snapshot/ (needs data/)
```
</details>

<details><summary>Diagnostics</summary>

```bash
uv run python scripts/sampling_comparison.py    # evidence for the sampling decision
uv run python scripts/language_audit_sample.py  # the 50+20 language audit sample
uv run python scripts/pilot_embedding.py        # CPU/MPS throughput + LanceDB smoke test
uv run python scripts/oracle_anchor_precheck.py # exploratory oracle-anchor pre-check on saved traces
uv run python scripts/technical_check.py        # 6 live Gemini calls on technical probes (needs a key)
```
</details>

## Data, credentials and disclosure

- **Data and credentials:** the Amazon Reviews 2023 data has no explicit redistribution licence.
  - Raw files, the corpus and the index stay out of Git and are rebuilt from checksum-verified
    sources.
  - The repository carries manifests, run records (with the passages shown to the model) and the
    minimised evidence snapshot.
  - API keys are read from an untracked `.env`.
- **AI assistance:** the work was AI-assisted (Claude for code, judgements and documents; GPT 6 for
  the stage research reports; Codex as an aid in the user's reviews). Details are in
  [REPORT.md §24](REPORT.md#24-ai-assistance-and-reused-code).
- **Hardware and runtime:** Apple M5 with 16 GB RAM; the final test run took 5 minutes. The budget
  was 8 hours, and the wall clock was about 13 hours. Details are in
  [REPORT.md §19](REPORT.md#19-environment-hardware-and-runtime) and
  [§21](REPORT.md#21-limitations-and-incomplete-work).
