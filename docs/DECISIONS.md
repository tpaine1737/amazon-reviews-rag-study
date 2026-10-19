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
| Generative model | `gemini-3.5-flash-lite` (stable), Gemini API Free Tier, `thinking_level=low`, no sampling parameters, dedicated project `aimultiple-rag` | Free tier listed on the official pricing page; JSON schema + thinking supported; free-tier limits 15 RPM / 250K TPM / 500 RPD. Replaced `gemini-3.8-flash` (20 RPD), see below |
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

### Generator: Gemini 3.8 Flash confirmed, Qwen evaluated and rejected (2026-10-19)

Free-tier status re-checked against the raw text of the official pages (not a summary):

- Pricing page, `gemini-3.8-flash` → Standard → Free Tier: input "Free of charge", output
  (including thinking tokens) "Free of charge". Batch is not available on the Free Tier.
- Available regions list includes Türkiye.
- New accounts start on the Free Tier; the Paid Tier requires linking a billing account and a $5
  prepay. **The API key must be created in a project without billing**, otherwise calls are paid.
- Free Tier content is "Used to improve our products". Acceptable for public Amazon data; to be
  disclosed in REPORT.md.
- Rate limits "are not guaranteed and actual capacity may vary", so the quota check stays a gate.

`qwen3.8-omni-flash` (Qwen Cloud) was considered as a replacement and rejected by the user:
its free quota is a one-time new-user grant (typically ~1M tokens per model, input+output
combined, 90 days), requires payment details, bills pay-as-you-go after exhaustion unless
"Free quota only" is switched on, and the model's eligibility could not be confirmed outside the
console. It supports only JSON Object mode (no JSON Schema), and only with thinking disabled.
If a Qwen fallback is ever needed, `qwen3.8-flash` (text model, JSON Schema with `strict`) is the
better candidate; a switch would happen before any baseline run, never mid-experiment.

`glm-5.3-flash-free` (OpenCode Zen) was tested and rejected: the free tier returns HTTP 403
`FreeTierError` outside the OpenCode client.

### Generator switched to `gemini-3.5-flash-lite` (2026-10-19, before any baseline run)

The real Free Tier limits shown in AI Studio (Rate Limit page, an existing free-tier project of the
same account) were:

| Model | RPM | TPM | RPD |
|---|---:|---:|---:|
| Gemini 3.8 Flash | 5 | 250K | **20** |
| Gemini 3.5 Flash Lite | 15 | 250K | **500** |
| Gemini 3.1 Flash Lite | 15 | 250K | 500 |

At 20 requests per day, the 120 base / 150 maximum generative calls would need 6–8 days, which
does not fit an eight-hour assessment (the test set alone needs ≥ 40 calls). The user chose
`gemini-3.5-flash-lite`: stable (model page last updated July 2026), free input/output on the
Standard Free Tier, structured outputs and thinking supported, 1,048,576 input / 65,536 output
tokens. The whole plan fits within one day's quota with a large margin. It is a lighter model than
3.8 Flash; this is a limitation to state in REPORT.md, and the same model is used for every
baseline and experiment arm.

A new dedicated AI Studio project `aimultiple-rag` (Free tier, no billing) holds the key
(`rag-assessment`), so the per-project quota is not shared with the account's other apps. The
account's only billed project (Appicon, Tier 1) is not used.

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
