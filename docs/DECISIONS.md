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

## Corpus: review-level hash sampling (corpus-v1, Stage 2)

Policy `corpus-policy-v1`, full text in [data_policy.md](data_policy.md); implemented in
`src/rag_assessment/corpus.py`; fingerprint and hard gates in
[`manifests/corpus_manifest.json`](../manifests/corpus_manifest.json).

| Decision (all confirmed by the user) | Value |
|---|---|
| Sampling unit | Review (every eligible, exact-byte-unique raw line) |
| Order | SHA-256 priority of `namespace LF category LF seed LF raw_fingerprint LF`, ascending |
| Namespace / seed | `aimultiple-stage2-review-sampling-v1` / `42` |
| Corpus / reserve | First 25,000 / next 5,000 (reserve is not part of the corpus; 0 promotions) |
| Caps or quotas | None (product, rating, date, helpfulness, verified) |
| Eligibility | Strict UTF-8 JSON object (no duplicate keys, no NaN); usable `parent_asin`; non-empty norm-v1 title or text |
| Dedup | Exact bytes of the physical line minus its terminal newline; smallest line kept, aliases recorded and byte-verified |
| Metadata | Left lookup on `parent_asin`, links stored as `metadata_source_ids`; no row duplication |
| Canonical record | Raw object unchanged + norm-v1 view + exposure-v1 view + field statuses + typed fields + locator (stream SHA-256, 1-based line) + raw fingerprint |
| Hosted exposure | URLs, e-mails and phone numbers masked as `[URL]`/`[EMAIL]`/`[PHONE]` in the exposure view only |
| Source IDs | `r{1-based line:06d}` (generated, not an Amazon ID) and `m-{parent_asin}` |

Result (corpus fingerprint `2a0795d2…`, all ten hard gates PASS, rebuild is byte-identical):

| | Value |
|---|---:|
| Raw review lines / exact-byte duplicates / eligible unique | 494,121 / 5,130 / 488,991 |
| Exclusions (parse, parent, empty text) | 0 |
| Reviews / products / metadata records | 25,000 / 11,794 / 11,794 |
| Review- and parent-level metadata match | 100% / 100% |
| Products with ≥3 / ≥10 reviews | 1,821 / 275 |
| Largest product / top-10 share | 0.7% / 4.8% |
| Review dates | 2003-05-30 … 2023-09-05 (0 unknown) |
| Ratings 1/2/3/4/5 | 3,558 / 1,438 / 1,853 / 2,909 / 15,242 |
| Masked reviews / metadata records | 20 / 11 |

### Why the Stage 1 product-level corpus was replaced

The Stage 2 data report recommended review-level sampling. Measuring the three options on the same
eligible universe ([`manifests/sampling_comparison.json`](../manifests/sampling_comparison.json))
showed that the Stage 1 argument ("review-level sampling leaves too few products with several
reviews") was overstated:

| | Review-level hash (adopted) | Product-level shuffle (Stage 1) | Product-level hash |
|---|---:|---:|---:|
| Products | 11,794 | 3,134 | 3,075 |
| Products with ≥3 reviews | **1,821** | 1,358 | 1,309 |
| Products with ≥10 reviews | 275 | **440** | 411 |
| Largest product share | **0.7%** | 6.0% | 11.4% |
| Top-10 share | **4.8%** | 19.5% | 26.8% |

Product-level sampling concentrates the corpus on whichever large products are drawn (a different
draw puts 11.4% of reviews on one product), and `random.shuffle` is not guaranteed stable across
Python versions. The user chose review-level hash sampling before any question, index or baseline
existed, so nothing downstream had to be redone.

### Data facts

- Schema is uniform: all 494,121 review lines have exactly `asin, helpful_vote, images,
  parent_asin, rating, text, timestamp, title, user_id, verified_purchase` with consistent types;
  `timestamp` is epoch milliseconds; there is no `sort_timestamp` / `helpful_votes` alias. Strict
  parsing found no duplicate keys or non-finite numbers. Metadata has one row per `parent_asin`.
- HTML remnants are common: norm-v1 removed `<br>`-type tags in 2,067 review fields and unescaped
  entities in 314; whitespace changed in 5,467.
- Metadata is thin for many products: `features` present for 31%, `description` 30%, `price` 22%,
  `details.Brand` 59%, `store` 97%, `details` 99%; **`categories` is empty for every record**.
  102 of 11,794 products have no descriptive field beyond the title.
- **Dataset reviews are not the product's full Amazon rating population** (measured on the Stage 1
  sample): dataset review counts are a median 32% of metadata `rating_number`, and mean ratings
  differ from `average_rating` by a median 0.33 stars. Questions must never treat them as the same.
- Language/structure audit of 50 reviews + 20 metadata records
  ([`audits/language_audit.json`](../audits/language_audit.json), labelled by Claude): 48/50
  reviews English, 2/50 Spanish; 6/50 titles are star templates ("Five Stars"); 12/20 metadata
  records have no features; listings contain unverified health claims; the category includes
  non-health items; one review describes recreational drug misuse (possible hosted safety-filter
  trigger).

## Embedding pilot on this machine

Apple M5, 16 GB RAM, macOS 27.0.1, Python 3.12.14, torch 2.14.1
([`manifests/embedding_pilot.json`](../manifests/embedding_pilot.json)).

| Backend | batch 16 | batch 32 | batch 64 |
|---|---:|---:|---:|
| CPU (texts/s) | 106 | 89 | 66 |
| MPS (texts/s) | 205 | 202 | 147 |

Re-run on corpus-v1 (exposure view of title+text). CPU and MPS embeddings agree (min cosine
0.9999999). Decision: **MPS, batch 32** for indexing (CPU stays the fallback in a clean
environment; saved vectors and outputs are the evidence).

BGE token lengths of review title+text: median 32, p90 104, p99 298, max 2,354. Only 0.86% of
reviews exceed 320 tokens and 0.18% exceed 512, so the planned 320-token chunking touches ~215
reviews. With 25,000 reviews + 11,794 metadata documents (~37K documents before chunking) the full
embedding pass should take about 3–4 minutes on MPS.

## Not decided yet

- Document builder details (identity header, metadata field rendering, chunk overlap) — the Stage 1
  report's starting values (320-token body, ≤64-token identity header, 40-token overlap) are the
  default; template titles such as "Five Stars" may be worth handling there.
- Who annotates answers and claims (human, assisted, or saved LLM-judge verdicts).
- Whether the question split is product-disjoint (optional per the Stage 2 report).
- How much source evidence the assessment ZIP carries: the dataset has no explicit redistribution
  licence, so the plan is checksum-verified rebuild + the evidence passages used in saved outputs.

## AI assistance disclosure

- The Stage 1 technology research report and the Stage 2 data research report were generated with
  GPT 6 at the user's request ([stage 1](stage1-research-report-tr.md),
  [stage 2](stage2-data-research-report-tr.md)).
- The 50+20 language audit labels were assigned by Claude, not by an independent human annotator.
- The task breakdown was reviewed with Codex.
- Verification of the report, the data profiling, and the code in this repository were produced
  with Claude Code (Claude Opus 5.5); every decision above was confirmed by the user.
