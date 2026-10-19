# Stage 1 Decisions

Status as of 2026-10-19. This file records the technology and corpus decisions taken before any
evaluation question was written, who confirmed them, and what was verified on this machine.
The full Stage 1 technology research (Turkish, AI-generated, see disclosure below) is in
[stage1-research-report-tr.md](stage1-research-report-tr.md).

## Confirmed stack

| Layer | Choice | Verified |
|---|---|---|
| Vector database | LanceDB OSS 0.40.0, local and persistent, exact (index-free) cosine search | Write → reopen → `bypass_vector_index()` search works; 20/20 exact self-retrieval |
| Embedding model | `BAAI/bge-base-en-v1.5` @ `a5beb1e3e68b9ab74eb54cfd186867f64f240e1a`, 768-d, L2-normalised, float32 | Revision exists and equals `main` on 2026-10-19 |
| Query prefix | `"Represent this sentence for searching relevant passages: "` (queries only) | From the model card |
| Generative model | `gemini-3.8-flash`, Gemini API Free Tier, `thinking_level=low`, no sampling parameters | Free tier listed on the official pricing page; 3.8 migration guide removes `temperature`/`top_p`/`top_k`; `minimal` thinking errors |
| Backup generator | `mistral-small-2603` (Mistral Free mode), only if Gemini quota fails before any baseline run | Not yet tested |
| Orchestration | Small custom Python pipeline + official SDKs, no RAG framework | — |
| Evaluation | Custom Python metrics recomputable offline from saved outputs | — |
| Environment | Python 3.12, uv, `pyproject.toml` + `uv.lock`; CPU-only torch wheels on Linux | `uv lock` resolves 69 packages; Linux resolves `torch==2.14.1+cpu` |

All seven pinned package versions in the report exist on PyPI and were the latest releases on
2026-10-19 (lancedb 0.40.0, sentence-transformers 6.1.0, torch 2.14.1, transformers 5.20.1,
google-genai 2.31.0, mistralai 3.2.0, uv 0.13.1). The local uv is 0.12.17, which reads the same
lockfile format.

Gemini free-tier rate limits are not published per model; they are per project and visible only in
AI Studio. The call budget from the report (≤150 generative calls, ~850K tokens upper bound) still
has to be checked against the real project quota before the first baseline run.

## Corpus: product-level sampling (deviation from the report)

The report proposed review-level reservoir sampling. Profiling the raw data showed that with
488,990 valid reviews over 60,274 products (median 2 reviews/product, 40% with a single review),
a uniform 25K review sample would spread over ~11,800 products with ~2.1 reviews each. That makes
questions about what reviewers of one product report, disagreements between reviewers, or
comparisons hard to build and verify.

Decision (confirmed by the user): **product-level sampling, no per-product cap.**

- Valid review: non-empty `text` or `title` (all 494,121 raw lines qualify).
- Exact duplicates on `(user_id, asin, timestamp, rating, title, text)` are removed (5,131); the
  first occurrence is kept and the later raw line numbers are stored as provenance.
- Sorted `parent_asin` list shuffled with seed 42; products taken whole until ≥ 25,000 reviews.
- Metadata joined on `review.parent_asin = metadata.parent_asin` (one metadata row per parent in
  this file, so the join cannot duplicate rows).

Result (frozen, hashes in [`manifests/corpus_manifest.json`](../manifests/corpus_manifest.json)):

| | Value |
|---|---:|
| Reviews | 25,356 |
| Products (parent_asin) | 3,134 |
| Metadata records | 3,134 (0 reviews without metadata) |
| Products with 1 review / ≥10 reviews | 1,242 / 440 |
| Largest product share | 6.0% (`B072NHL9JQ`, 1,520 reviews) |
| Top-10 products share | 19.5% |

Caps of 500/300/200/100 reviews per product were evaluated and rejected by the user in favour of
keeping each sampled product's full review set. The popularity skew is a known property of the
corpus and a candidate weakness to investigate later.

### Corrections and data facts found while profiling

- **The dataset's reviews are not the product's full Amazon rating population.** For sampled
  products the number of reviews in the dataset is a median 32% of metadata `rating_number`, and
  the mean dataset rating differs from metadata `average_rating` by a median 0.33 stars (products
  with ≥10 reviews). Questions must never treat the two as interchangeable. One product
  (`B072NHL9JQ`) has more dataset reviews (1,520) than its `rating_number` (464).
- Metadata is sparse: `price` 17%, `features` 27%, `description` 30%, `details.Brand` 51%,
  `store` 96%, `details` 98%, `title` 100%. There is no top-level `brand` field. Review+metadata
  questions have to be built around fields that actually exist.
- `timestamp` is Unix epoch milliseconds.
- The category is noisy (it includes e.g. wedding napkins, dog clippers and trash bags).

### Source identifiers

- Review: `r{raw_line:06d}` (0-based line in the raw reviews file whose SHA-256 is recorded).
- Metadata: `m-{parent_asin}`.
- All raw fields are kept unchanged in `data/corpus/*.jsonl`.

## Embedding pilot on this machine

Apple M5, 16 GB RAM, macOS 27.0.1, Python 3.12.14, torch 2.14.1
([`manifests/embedding_pilot.json`](../manifests/embedding_pilot.json)).

| Backend | batch 16 | batch 32 | batch 64 |
|---|---:|---:|---:|
| CPU (texts/s) | 112 | 97 | 66 |
| MPS (texts/s) | 209 | 209 | 154 |

CPU and MPS embeddings agree (min cosine 0.9999998). Decision: **MPS, batch 32** for indexing
(CPU stays the fallback in a clean environment; saved vectors and outputs are the evidence).

BGE token lengths of review title+text: median 33, p90 111, p99 319, max 2,304. Only 0.99% of
reviews exceed 320 tokens and 0.26% exceed 512, so the planned 320-token chunking touches ~250
reviews. With ~29K documents the full embedding pass should take a few minutes on MPS.

## Not decided yet

- Document builder details (identity header, metadata field rendering, chunk overlap) — the report's
  starting values (320-token body, ≤64-token identity header, 40-token overlap) are the default.
- Gemini quota check and smoke requests (needs the user's `GEMINI_API_KEY` in `.env`).
- Who annotates answers and claims (human, assisted, or saved LLM-judge verdicts).

## AI assistance disclosure

- The Stage 1 technology research report was generated with GPT 6 at the user's request.
- The task breakdown was reviewed with Codex.
- Verification of the report, the data profiling, and the code in this repository were produced
  with Claude Code (Claude Opus 5.5); every decision above was confirmed by the user.
