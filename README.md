# AIMultiple RAG Assessment

Second-round AIMultiple assessment: incrementally build and evaluate a retrieval-augmented generation (RAG) system using Amazon Health and Personal Care reviews and product metadata.

The work will cover data preparation, retrieval, answer generation, and evaluation, with decisions and experiments documented as the project develops.

## Current status

Stage 1 is in progress:

- [x] Stack chosen and verified (LanceDB, BGE-base-en-v1.5, gemini-3.5-flash-lite, uv). See [docs/DECISIONS.md](docs/DECISIONS.md).
- [x] Raw data downloaded and hashed; corpus-v1 frozen with review-level hash sampling (25,000 reviews, 11,794 products, 100% metadata match). Policy: [docs/data_policy.md](docs/data_policy.md).
- [x] Embedding and LanceDB pilot run on the development machine.
- [x] Gemini free-tier smoke test passed (gemini-3.5-flash-lite).
- [x] Dense RAG baseline: documents/chunks (docs-v1), BGE + LanceDB exact index, retrieval and evidence packets (pack-v1), RAG-P1 / NR-P1 generation with validation and run records. Settings: [configs/baseline.toml](configs/baseline.toml).
- [x] Evaluation set drafted (30 questions, 10 dev / 20 test) with exact evidence spans; rules in [evaluation/annotation_guidelines.md](evaluation/annotation_guidelines.md).
- [x] Blind second pass by the user (Codex-assisted, disclosed) and eval-v1 freeze ([evaluation/evaluation_manifest.json](evaluation/evaluation_manifest.json)): answerability agreement 30/30, 29 accepted, 1 revised.
- [x] Metric specification, judgement rubric, deterministic scorer and synthetic validity suite ([evaluation/metric_spec.md](evaluation/metric_spec.md)).
- [x] Gated development-baseline runner (needs the frozen evaluation set and a passing sanity suite; both gates now pass) with an offline self-test.
- [x] Development baselines run (RAG and no-retrieval, 20/20 calls), judged (Claude first pass, user second review on 14 rows) and scored: RAG A 0.85 vs no-retrieval 0.15.
- [x] Observed weakness (product identity loss), four hypotheses and Experiment 1 pre-registration ([analysis/stage8_hypotheses_e1_preregistration.md](analysis/stage8_hypotheses_e1_preregistration.md)).
- [x] Experiment 1 (product-coherent selection) and Experiment 2 (distractor removal) on dev; E1 selected; final test protocol registered ([analysis/final_test_protocol.md](analysis/final_test_protocol.md)).
- [x] Final test on the 20 held-out questions (B, NR, E1, E2) and the report: [REPORT.md](REPORT.md).

Decisions and their chronology are in [RESEARCH_LOG.md](RESEARCH_LOG.md).

## Setup

Requires [uv](https://docs.astral.sh/uv/) and Python 3.12 (uv will fetch it if missing).

```bash
uv sync --locked
cp .env.example .env   # then add GEMINI_API_KEY
```

On Linux the lockfile installs CPU-only torch wheels.

## Reproducing the corpus

```bash
uv run python scripts/download_data.py      # ~93 MB into data/raw/, verifies SHA-256 against manifests/raw_sources.json
uv run python -m rag_assessment.corpus      # writes data/corpus/*.jsonl + manifests, fails unless every hard gate passes
```

The build is deterministic: the `corpus_fingerprint` in `manifests/corpus_manifest.json` and every file
digest listed there must match after a rebuild. The rules are in [docs/data_policy.md](docs/data_policy.md).

## Building the baseline index

```bash
uv run python -m rag_assessment.documents   # data/index/{documents,chunks}.jsonl + manifests/documents_manifest.json
uv run python -m rag_assessment.index       # BGE embeddings + LanceDB table + manifests/index_manifest.json
uv run python scripts/technical_check.py    # 6 live Gemini calls on 3 technical probes, output under runs/
```

All API attempts are appended to `runs/api_ledger.jsonl`.

## Evaluation set

```bash
uv run python -m rag_assessment.evalset plan      # split + slot reservations (source properties only)
uv run python -m rag_assessment.evalset dossier B0C9FZ39BL   # every canonical source of a product
uv run python -m rag_assessment.evalset build     # evaluation/drafts.json -> canonical files + automatic checks
uv run python scripts/make_blind_review.py        # evaluation/review/blind_review.html for the blind second pass
uv run python -m rag_assessment.evalset ingest ~/Downloads/blind_review_results.json   # apply review + review_revisions.jsonl; freeze v1 when all end accepted
```

## Metrics and development baseline

```bash
uv run python scripts/run_sanity_checks.py        # synthetic metric validity suite + adapter checks (must pass)
uv run python scripts/selftest_baseline.py        # offline end-to-end self-test of the Stage 7 pipeline
uv run python -m rag_assessment.baseline run      # gate check + planned call order (add --execute to run; needs a frozen eval set)
uv run python -m rag_assessment.baseline sheets   # judgement sheets (correctness view with conditions masked) + judgments template
uv run python -m rag_assessment.baseline score    # per-question scores, development_summary.json and CSVs, from saved outputs only
uv run python scripts/make_second_review.py       # analysis/second_review/second_review.html for the user's second review
uv run python -m rag_assessment.baseline review ~/Downloads/second_review_results.json   # apply the second review
```

## Experiments and final test

```bash
uv run python -m rag_assessment.experiments run E1 --execute   # E1 on dev (product-coherent selection); E2 likewise
uv run python -m rag_assessment.experiments sheets E1          # judgement views; rows identical to B are copied
uv run python -m rag_assessment.experiments score E1           # paired comparison with B
uv run python scripts/make_second_review.py E1                 # second-review page for the variant's changed rows
uv run python -m rag_assessment.baseline review ~/Downloads/second_review_results_E1.json runs/e1_product_coherent_dev/judgments.jsonl
uv run python -m rag_assessment.final_test run                 # gates + plan (add --execute for the one test run)
uv run python -m rag_assessment.final_test sheets              # judgement views + template
uv run python -m rag_assessment.final_test score               # runs/final_test/final_test_summary.json
uv run python scripts/make_second_review.py final              # second-review page for the final test
```

Pre-registrations: [analysis/stage8_hypotheses_e1_preregistration.md](analysis/stage8_hypotheses_e1_preregistration.md)
and [analysis/final_test_protocol.md](analysis/final_test_protocol.md). Results and discussion:
[REPORT.md](REPORT.md).

Optional diagnostics:

```bash
uv run python scripts/sampling_comparison.py    # evidence for the sampling decision, manifests/sampling_comparison.json
uv run python scripts/language_audit_sample.py  # prints the 50+20 audit sample; labels in audits/language_audit.json
uv run python scripts/pilot_embedding.py        # CPU/MPS throughput + LanceDB smoke, manifests/embedding_pilot.json
uv run python scripts/gemini_smoke.py           # 5 live Gemini calls (needs GEMINI_API_KEY), output under runs/
```

## Data and credentials

Keep Amazon datasets, generated indexes, API keys, and other credentials out of Git. Datasets live locally under `data/` (git-ignored); only small manifests with URLs, hashes, counts and selected product IDs are committed. Credentials are loaded from environment variables or an untracked `.env` file.
