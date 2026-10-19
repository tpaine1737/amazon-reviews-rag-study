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

No evaluation questions, baseline runs, hypotheses or predictions yet.
