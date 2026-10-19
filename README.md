# AIMultiple RAG Assessment

Second-round AIMultiple assessment: incrementally build and evaluate a retrieval-augmented generation (RAG) system using Amazon Health and Personal Care reviews and product metadata.

The work will cover data preparation, retrieval, answer generation, and evaluation, with decisions and experiments documented as the project develops.

## Current status

Stage 1 is in progress:

- [x] Stack chosen and verified (LanceDB, BGE-base-en-v1.5, gemini-3.5-flash-lite, uv). See [docs/DECISIONS.md](docs/DECISIONS.md).
- [x] Raw data downloaded and hashed; corpus-v1 frozen with review-level hash sampling (25,000 reviews, 11,794 products, 100% metadata match). Policy: [docs/data_policy.md](docs/data_policy.md).
- [x] Embedding and LanceDB pilot run on the development machine.
- [x] Gemini free-tier smoke test passed (gemini-3.5-flash-lite).
- [ ] Document builder and full index.
- [ ] Evaluation set, baselines, experiments, report.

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

Optional diagnostics:

```bash
uv run python scripts/sampling_comparison.py    # evidence for the sampling decision, manifests/sampling_comparison.json
uv run python scripts/language_audit_sample.py  # prints the 50+20 audit sample; labels in audits/language_audit.json
uv run python scripts/pilot_embedding.py        # CPU/MPS throughput + LanceDB smoke, manifests/embedding_pilot.json
uv run python scripts/gemini_smoke.py           # 5 live Gemini calls (needs GEMINI_API_KEY), output under runs/
```

## Data and credentials

Keep Amazon datasets, generated indexes, API keys, and other credentials out of Git. Datasets live locally under `data/` (git-ignored); only small manifests with URLs, hashes, counts and selected product IDs are committed. Credentials are loaded from environment variables or an untracked `.env` file.
