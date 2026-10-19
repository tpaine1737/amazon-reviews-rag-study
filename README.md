# Build and Investigate a RAG System — Amazon Health & Personal Care

An AIMultiple assessment. The project builds a dense RAG pipeline over 25,000 Amazon reviews and
11,794 products, compares it with the same model without retrieval, finds a weakness (**product
identity is lost across the pipeline**), and tests one pre-registered explanation in two connected
experiments. The selected approach is then evaluated once on 20 held-out questions.

**Result:** retrieval makes the system work (test answer score 0.875 against 0.00 without
retrieval). The product-coherent selector raised evidence coverage and grounding and cut
wrong-identity answers, but **did not improve answer quality on the held-out test**
(−0.025, one half-point on one question). Neutral and negative results are reported as measured.

![Answer score by condition on dev and test](figures/fig1_answer_scores.svg)

## Results at a glance (test: 20 held-out questions, run once)

| | B: dense RAG | NR: no retrieval | **E1: product-coherent (selected)** | E2: distractor removal |
|---|---|---|---|---|
| Answer score A | **0.875** | 0.00 | 0.85 | 0.80 |
| Evidence in the selected 5 (H@5) | 0.82 | n/a | **0.88** | 0.76 |
| Grounding G | 0.91 | n/a | **0.97** | 0.95 |
| Answers with a wrong-identity claim | 2 | 0 | 1 | 1 |
| Correct abstentions (insufficient questions) | 3/3 | 0/3 | 2/3 | 3/3 |

Paired A differences:
- E1 − B = −0.025 (1 win / 17 ties / 2 losses).
- E2 − B = −0.075.
- B − NR = +0.875 (20 / 0 / 0).

The anchor product was chosen wrongly in 3 of 20 test questions.

## Start here (for reviewers)

| Document | What it contains |
|---|---|
| [REPORT.md](REPORT.md) | Methods, architectural choices, leakage control, metric validity, results (overall and per category), three cases, alternative explanations, uncertainty, hardware and runtime, API call counts, incomplete work |
| [results/index.html](results/index.html) | A one-page visual summary with all figures and tables. Download the repository and open the file in a browser; GitHub shows only its source. |
| [RESEARCH_LOG.md](RESEARCH_LOG.md) | Chronology: source links, hypotheses, selection rationale, predictions, experimental decisions |
| [analysis/stage8_hypotheses_e1_preregistration.md](analysis/stage8_hypotheses_e1_preregistration.md) | Trace diagnosis, four hypothesis cards, the E1 pre-registration and the E2 registration, all committed before the runs |
| [analysis/final_test_protocol.md](analysis/final_test_protocol.md) | The test protocol, committed before any test retrieval |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Every decision with its rationale; [docs/](docs/) also holds the stage research reports (GPT 6, Turkish) |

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
scratch copy, or restore the originals afterwards with `git restore runs/`.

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
| `analysis/` | Dev summaries and judgement sheets, the pre-registrations, the final test protocol, `chronology.json` |
| `figures/`, `results/` | Generated figures (SVG/PNG) and the single-file results page |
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
  was 8 hours, and the wall clock was about 12 hours. Details are in
  [REPORT.md §19](REPORT.md#19-environment-hardware-and-runtime) and §21.
