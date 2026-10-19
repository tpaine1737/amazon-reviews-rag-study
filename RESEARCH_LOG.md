# Research Log

Chronological record of sources, decisions, hypotheses and predictions. Entries are committed
before the runs they describe, so the git history shows the order of decisions.

## 2026-10-19 — Stage 1: stack and corpus

**Sources consulted for the stack** (details and further links in
[docs/stage1-research-report-tr.md](docs/stage1-research-report-tr.md)):

- Amazon Reviews 2023 dataset page and schema — https://amazon-reviews-2023.github.io/
- BGE model card (query prefix, normalisation, score interpretation) — https://huggingface.co/BAAI/bge-base-en-v1.5
- FAISS index selection guidelines (exact search for small query counts) — https://github.com/facebookresearch/faiss/wiki/Guidelines-to-choose-an-index
- LanceDB vector search docs (index-free exact search, distance types) — https://docs.lancedb.com/search/vector-search
- Gemini API pricing, rate limits and Gemini 3.8 migration notes — https://ai.google.dev/gemini-api/docs/pricing, https://ai.google.dev/gemini-api/docs/rate-limits, https://ai.google.dev/gemini-api/docs/whats-new-gemini-3.8

Candidate primary sources for Part 2 (not yet used for a hypothesis): BLaIR (arXiv:2403.03952),
Lost in the Middle (arXiv:2307.03172), ALCE (EMNLP 2023).

**Decisions** (full record in [docs/DECISIONS.md](docs/DECISIONS.md)):

1. Stack confirmed: LanceDB exact cosine, BGE-base-en-v1.5 (pinned revision), gemini-3.8-flash
   free tier with low thinking, custom Python pipeline, uv lockfile.
2. Sampling changed from review-level to **product-level, no per-product cap**, after profiling
   showed that review-level sampling would leave ~2 reviews per product. Corpus frozen:
   25,356 reviews, 3,134 products, 3,134 metadata records.
3. Embedding backend: MPS batch 32 (2x CPU throughput, identical vectors).

**Observations that may matter later**

- Dataset review counts are a median 32% of metadata `rating_number`; mean ratings differ from
  `average_rating` by a median 0.33 stars.
- One product holds 6.0% of the corpus and the top 10 hold 19.5%; popularity skew could bias
  dense retrieval toward heavily reviewed products.
- Metadata fields that review+metadata questions might rely on are often missing (price 17%,
  features 27%, description 30%, brand 51%).

## 2026-10-19 — Generator confirmed

- Gemini 3.8 Flash free tier re-verified from the raw official pricing, regions and billing pages
  (free input/output on Standard, Türkiye supported, no card; key must live in a project without
  billing; free-tier content is used to improve Google products; limits not guaranteed).
- Qwen3.8-Omni-Flash considered and rejected: one-time, card-gated 90-day quota, unconfirmed
  eligibility, JSON Object mode only. Details in docs/DECISIONS.md.
- GLM-5.3-Flash Free via OpenCode Zen (`glm-5.3-flash-free`) tested with the user's Zen key:
  1 API call, HTTP 403 `FreeTierError` ("OpenCode's free tier can only be used from within
  OpenCode"). The free tier is locked to the OpenCode client, so it cannot serve this pipeline.
  Rejected; no workaround attempted. Z.ai's own API has no free tier and OpenRouter currently
  lists no `glm-5.3-flash:free` variant.
- AI Studio showed the real Free Tier limits: Gemini 3.8 Flash 5 RPM / 250K TPM / **20 RPD**,
  Gemini 3.5 Flash Lite 15 RPM / 250K TPM / 500 RPD. 20 RPD cannot carry the 120–150 planned calls
  in an eight-hour window, so the generator was switched to `gemini-3.5-flash-lite` before any
  baseline run (user decision). New dedicated Free-tier project `aimultiple-rag` created for the key.
- Smoke gate passed (`runs/smoke-20261019T070449Z`): 5/5 requests completed, finished with STOP,
  schema-valid, citations only from supplied IDs; the insufficient-evidence probe abstained
  correctly. 1,668 tokens total, mean latency 1.2 s, returned model `gemini-3.5-flash-lite`.
  `thinking_level=LOW` was accepted but no thought tokens were reported.
- API calls so far: Gemini 5 (smoke), OpenCode Zen 1 (rejected probe).

## 2026-10-19 — Stage 2: data selection, preprocessing and corpus freeze

**Input:** Stage 2 data research report (GPT 6, [docs/stage2-data-research-report-tr.md](docs/stage2-data-research-report-tr.md)),
written without downloading the data. Its open schema questions were answered from the raw files
first: uniform 10-field schema, `timestamp` in ms, `helpful_vote` (no alias), no duplicate keys or
NaN, one metadata row per parent.

**Conflict re-decided:** the report proposed review-level sampling, contradicting the Stage 1
product-level corpus. Measured on the same universe (`manifests/sampling_comparison.json`):
review-level hash gives 11,794 products, 1,821 with ≥3 reviews, largest product 0.7%; the Stage 1
corpus had 3,134 products, 1,358 with ≥3 reviews, largest 6.0% (another product-level draw: 11.4%).
The Stage 1 claim that review-level sampling leaves too few multi-review products was overstated.
User chose review-level SHA-256 sampling (seed 42, 25,000 + 5,000 reserve).

**Other decisions (user):** report's canonical contract with short IDs (raw + norm-v1 + exposure-v1
views, field statuses, stream-SHA locators, exact-byte dedup with byte-verified aliases, membership
lists, fingerprinted manifest); mask URLs/e-mails/phones in the hosted view; run the 50+20
language audit. Exact-byte dedup finds 5,130 duplicates vs 5,131 with the Stage 1 field-tuple rule.

**Result:** corpus-v1 frozen, fingerprint `2a0795d2…`, all hard gates pass, rebuild byte-identical.
25,000 reviews, 11,794 products, 100% metadata match, 0 exclusions, 20 reviews and 11 metadata
records masked. Audit: 48/50 English reviews, 6/50 star-template titles, thin metadata for most
products, `categories` empty everywhere. Embedding pilot re-run on corpus-v1: MPS ~200 texts/s.

No evaluation questions, baseline runs, hypotheses or predictions yet.
