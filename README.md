# AIMultiple RAG Assessment

Second-round AIMultiple assessment: incrementally build and evaluate a retrieval-augmented generation (RAG) system using Amazon Health and Personal Care reviews and product metadata.

The work will cover data preparation, retrieval, answer generation, and evaluation, with decisions and experiments documented as the project develops.

## Current status

Stage 1 is in progress:

- [x] Stack chosen and verified (LanceDB, BGE-base-en-v1.5, gemini-3.5-flash-lite, uv). See [docs/DECISIONS.md](docs/DECISIONS.md).
- [x] Raw data downloaded and hashed; product-level corpus frozen (25,356 reviews, 3,134 products).
- [x] Embedding and LanceDB pilot run on the development machine.
- [ ] Document builder, full index, Gemini smoke test.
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
uv run python -m rag_assessment.corpus      # writes data/corpus/*.jsonl and manifests/corpus_manifest.json
```

The corpus build is deterministic; the resulting file hashes must match `manifests/corpus_manifest.json`.

Optional diagnostics:

```bash
uv run python scripts/profile_data.py       # raw-data statistics, manifests/data_profile.json
uv run python scripts/pilot_embedding.py    # CPU/MPS throughput + LanceDB smoke, manifests/embedding_pilot.json
```

## Data and credentials

Keep Amazon datasets, generated indexes, API keys, and other credentials out of Git. Datasets live locally under `data/` (git-ignored); only small manifests with URLs, hashes, counts and selected product IDs are committed. Credentials are loaded from environment variables or an untracked `.env` file.
