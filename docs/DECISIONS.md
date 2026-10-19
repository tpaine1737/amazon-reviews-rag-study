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

## Dense RAG baseline (Stage 3–4)

Input: the GPT 6 Stage 3–4 integrated report
([stage3-4-integrated-research-report-tr.md](stage3-4-integrated-research-report-tr.md)). All
parameters live in [`configs/baseline.toml`](../configs/baseline.toml); every run stores the
resolved config and its SHA-256.

**Conflict re-decided:** the report specified `gemini-3.8-flash` via the Interactions API. The user
kept `gemini-3.5-flash-lite` via `generateContent` (3.8 Flash allows 20 requests/day on this
account; the 3.5 Lite path is already smoke-tested and stateless).

**New decisions (user):**

| Area | Decision |
|---|---|
| Representation | Separate review and metadata documents. Review embedding text = metadata product title as identity prefix (≤64 BGE tokens incl. label) + labelled review title/text. Star-template titles ("Five Stars", 13.1% of reviews) are kept as written. |
| Output contract | The report's four-field JSON (`answer`, `answer_status` answered/partial/abstained, `citations`, `limitation`), response-local labels S1…Sn mapped to source IDs, prompts RAG-P1 and NR-P1 verbatim, ≤180 words; a local validator flags contract problems and never repairs. |
| Token counting | Local estimate (BGE tokens × 1.2) against the 3,000-token evidence budget; Gemini `countTokens` only if the estimate exceeds it; each response's real prompt-token count is recorded for reconciliation. |

**Adopted from the report without change** (consistent with earlier decisions): pinned BGE (CLS,
fp32, normalised), LanceDB exact cosine without ANN, 10 recorded candidates and 5 packed chunks,
order by (cosine distance, chunk_id) with over-fetch for boundary ties, no reranker / MMR / query
rewrite / filters / quotas / full metadata attachment, whole-group packing dropped from the bottom
with no backfill, rating/date/verified shown to the model but not embedded, `user_id` never shown,
RAG called even with empty evidence, one transient retry per request (global reserve 20),
completed answers never regenerated for quality, requests cached by content fingerprint.

### Documents and chunks (docs-v1 / chunk-v1)

[`manifests/documents_manifest.json`](../manifests/documents_manifest.json):

| | Value |
|---|---:|
| Documents (reviews / metadata) | 36,794 (25,000 / 11,794) |
| Chunks (reviews / metadata) | 39,585 (25,269 / 14,316) |
| Documents split into several chunks (reviews / metadata) | 217 / 1,687 |
| Review chunks with identity prefix / prefixes truncated | 24,998 / 52 |
| Encoder tokens incl. special tokens (median / max / limit) | 87 / 386 / 512 |

Metadata bodies render title, features, description, details (sorted keys) and listing snapshot
values (price at crawl, listing average rating with rating count) as labelled lines; lines are packed
whole into ≤320-token chunks and only a single over-long line is windowed. Chunk text is cut from
the source string by tokenizer offsets, so casing and punctuation are preserved.

### Index (index-v1)

[`manifests/index_manifest.json`](../manifests/index_manifest.json): 39,585 rows embedded with the
pinned BGE (modules Transformer → Pooling → Normalize) on MPS, batch 32, float32, in 366 s
(108 chunks/s; metadata chunks are longer than the pilot's reviews). LanceDB 0.40.0 table version 1,
cosine, no ANN index; vectors SHA-256 `4cdab5c7…`. Acceptance checks pass: row count, schema,
finite unit-norm vectors, identical probe results after closing and reopening the table.

### Retrieval, packing and generation (pack-v1, RAG-P1 / NR-P1)

- `rag_assessment.retrieval`: exact search over the whole index, 50 rows over-fetched and sorted by
  (distance, chunk_id) with automatic widening if the 10th-place distance ties the last row read;
  top 10 recorded, top 5 packed. Labels S1…Sn per canonical source in order of first appearance;
  a review group adds its product's title as a separate `identity_prefix` metadata segment the
  first time that product appears; a metadata hit that repeats an already shown title shows only
  its new lines. The packet stores candidates, omissions with reasons, segments, the citation map
  (label → source, chunks, spans, origin), the exact context text and its SHA-256, and token counts.
- `rag_assessment.generation`: RAG-P1 / NR-P1 verbatim, shared JSON schema (with the
  `answer_status` enum), `thinking_level=LOW`, 2,048-token output cap, 90 s timeout, no sampling
  parameters, no tools or history. Validator flags: malformed JSON, missing/extra fields, unknown
  label, citation list ≠ inline order, no inline citation in a non-abstention, NR citation, over
  180 words. Every HTTP attempt goes to [`runs/api_ledger.jsonl`](../runs/api_ledger.jsonl);
  completed requests are cached by request fingerprint (cache not committed; run records are).

### Technical acceptance check (`runs/technical-20261019T082834Z`)

Three technical probes, not evaluation questions; 6 generation calls, all completed.

| Probe | Top-5 types | B (RAG-P1) | NR (NR-P1) |
|---|---|---|---|
| T1 leggings fit/comfort | 1 metadata + 4 reviews | answered, cites S2/S5, valid | answered with unsupported generalisations ("reviewers generally report…") |
| T2 boiling point of mercury (out of scope) | 5 unrelated metadata | abstained, valid | answered (629.88 K) |
| T3 HoMedics Jet Spa warranty | 2 metadata + 3 reviews | correct "2-year warranty" but no inline [S1] → flags `no_inline_citation`, `citation_list_mismatch` | abstained |

Token reconciliation with 4 `countTokens` calls: RAG-P1 system prompt 646 Gemini tokens; evidence
blocks are 1.06–1.19 Gemini tokens per BGE token, so the 1.2 factor is a conservative estimate
(T2, with many numbers and symbols, comes closest). Real prompt usage matches the parts
(T1: 646 + 777 + question/wrapper ≈ 1,453). No thought tokens were reported at `LOW`.

## Evaluation set (Stage 5)

Input: the GPT 6 Stage 5 report
([stage5-evaluation-dataset-research-report-tr.md](stage5-evaluation-dataset-research-report-tr.md)).
Rules: [`evaluation/annotation_guidelines.md`](../evaluation/annotation_guidelines.md) (written before
drafting). Tooling: `rag_assessment.evalset` (`plan`, `dossier`, `build`, `ingest`).

**Conflict re-decided:** the report uses long source IDs (`review:<stream SHA>:<line>`) in gold; the
user kept the short IDs (`r000050`, `m-<parent_asin>`), whose locators carry the same information.

**New decisions (user):**

| Area | Decision |
|---|---|
| Who annotates | Claude drafts evidence-first from canonical records (quotes machine-verified); the user does the blind second pass (own judgement first, then the draft gold is revealed and the first pass locks) and accepts / revises / rejects. Disclosed as AI draft + human verification. |
| Set design | The report's design: 30 questions (10 dev / 20 test); metadata 5, single review 5, review+metadata 8, multi-review 6, evidence limits 6 (4 insufficient + 2 partial); ≤6 replacement candidates; product-group SHA-256 split (seed 42, mod 3), one question per product. |

Measured before drafting: the split puts 3,839 products in the dev pool and 7,955 in the test pool;
every category has hundreds to thousands of source-eligible candidates; almost all products fit the
≤20 reviews / ≤1,000 words scope limit (≈2 reviews per product in corpus-v1); no long review text
is shared across products, so groups are single `parent_asin`s.

**Status:** 30 questions drafted from the first reserved candidate of every slot (no pre-screen
rejections, no replacement candidates used); all automatic checks pass (quotes match spans,
sources belong to the product, set coverage, answerability invariants, joint/synthesis/single
source rules, exact 10/20, category and 8/1/1 + 16/1/3 answerability counts, one question per
product). Five products were partly unblinded in chat before the review
([`evaluation/blinding_notes.json`](../evaluation/blinding_notes.json)).

**Blind second pass and freeze:** done by the user, who reported using Codex as an assistant at one
point. This is recorded in `annotation.review_assistance`,
[`evaluation/review_attestation.json`](../evaluation/review_attestation.json) and the manifest; the
page export is kept verbatim in
[`evaluation/blind_review_results.json`](../evaluation/blind_review_results.json), whose
reviewer/mode fields read "Codex" / `independent_model_blind_review`. The second pass is therefore
not a fully unassisted human verification, and the report lists this as a limitation. Blind
answerability agreement 30/30; 29 accepted, 1 revised: in q-966ed90a, evidence E2 was extended to
`r212018` text [54, 263) so that it supports the whole of fact F2 (answer and answerability
unchanged; [`evaluation/review_revisions.jsonl`](../evaluation/review_revisions.jsonl), applied on
top of the committed `drafts.json`, all automatic checks re-run and pass). All 30 are
`source_verified`; **eval-v1 frozen** on 2026-10-19
([`evaluation/evaluation_manifest.json`](../evaluation/evaluation_manifest.json), SHA-256 of 14
files). Any later change goes to `evaluation/annotation_changes.jsonl`.

## Metrics and development-baseline protocol (Stages 6–7)

Input: the GPT 6 Stage 6–7 report
([stage6-7-evaluation-baseline-research-report-tr.md](stage6-7-evaluation-baseline-research-report-tr.md)).
Binding files: [`evaluation/metric_spec.md`](../evaluation/metric_spec.md) (`stage6-metric-spec-v1`),
[`evaluation/judgment_rubric.md`](../evaluation/judgment_rubric.md) (`judgment-rubric-v1`); code
`rag_assessment.scoring` (`scorer-v1`) and `rag_assessment.baseline` (`stage7-baseline-protocol-v1`).

**Conflicts re-decided (user): keep the earlier decisions.** The report again assumed
`gemini-3.8-flash` + Interactions, long source IDs, and up to 70 `countTokens` calls in the
baseline; the project keeps `gemini-3.5-flash-lite` + `generateContent`, short IDs, and
`countTokens` only when the local estimate exceeds the budget.

**New decisions (user):**

| Area | Decision |
|---|---|
| Order of work | Build Stage 6 now; the dev baseline (including dev retrieval traces) waits until the evaluation set is blind-reviewed and frozen — the report's STOP gate. `baseline run --execute` refuses to start without `evaluation/evaluation_manifest.json` and a passing sanity suite. |
| Semantic judgements | Claude records every first-pass judgement from a condition-masked correctness sheet and a separate grounding sheet; the user does the mandatory second review (all E/U, partial/insufficient, and one hash-selected dev question per category, both conditions). Disclosed: Claude is not condition-blind. |
| Metric spec | The report's specification as written: H@5 (primary) + C@5 + D; delivery-aware A (0/0.5/1) with C_fact and E/U; G (primary) + V/CC/CP; CAR / FA-corpus / UAR / FA-context; question-macro means with n_scored/n_eligible; paired RAG−NR deltas with win/tie/loss and the leave-one-product-group-out range; no p-values or confidence intervals; k = 5 fixed (the optional pre-baseline k tuning of Stage 3–4 is dropped); five RAG→NR and five NR→RAG pairs ordered by SHA-256. |

**Built and verified (no API calls):**

- Synthetic validity suite ([`evaluation/metric_sanity_checks.json`](../evaluation/metric_sanity_checks.json)):
  R01–R12, S01–S16 and two aggregation checks, 31/31 pass; plus 8 adapter checks on real chunks and
  packets with synthetic gold (span visibility, title prefix ≠ feature, long-review windows, typed
  price, masked text never visible, packet ⊆ top-5 groups), 8/8 pass. A mutation test showed the
  suite did not catch "every produced label counts as valid"; S16 (label not in the delivered
  packet) was added and now catches it.
- `scripts/selftest_baseline.py`: two synthetic, non-evaluation questions through real retrieval, a
  fake generator, judgement sheets, synthetic judgements and scoring — 10/10 checks pass, and the
  real run is confirmed blocked.
- Packing fix (`pack-v1.1`): a metadata hit now drops its title line only if the *full* title was
  already shown; previously a truncated identity prefix (52 reviews) could hide the rest of the
  title. Found while writing the visibility adapter, before any baseline run.

## Weakness, hypotheses and Experiment 1 (Stage 8)

Input: Stage 8 report (GPT 6, [stage 8](stage8-hypothesis-research-report-tr.md)). The report had
no dev results. It offers H1–H4 as conditional candidates for a hypothetical symptom, and its rule
is to diagnose the real traces first and drop the classes they exclude. That diagnosis and the
pre-registration are in
[`analysis/stage8_hypotheses_e1_preregistration.md`](../analysis/stage8_hypotheses_e1_preregistration.md).

**Conflict noted:** the report's "baseline to keep" table lists an older stack (gemini-3.8-flash,
the Interactions API, long source IDs). The real frozen B stays as built.

**Decisions (user):**

| Area | Decision |
|---|---|
| Observed weakness | **Product identity is lost across the pipeline.** 3 of 10 dev questions, covering all of RAG's lost A: representation (q-719acc65), selection (q-74fe36fc), attribution to the asked product (q-966ed90a, q-74fe36fc). |
| Hypotheses | H1 title-less metadata chunks in the embedding view; H2 product-incoherent top-5 selection; H3 weak product identity in review headers; H4 no identity-check instruction. The report's H1 (rank-1 anchor), H3 (packing loss) and H4 (sufficient packet, missing fact) are ruled out by the traces. |
| Experiment 1 | **H2**: gold-free product-coherent selector over the same 10 candidates. The anchor is the product with the most chunks, ties going to the best rank; its chunks fill the slots first, then the rest in rank order. Everything else is as in B. Primary endpoints: paired ΔH@5 and the count of wrong-identity answers. |
| q-74fe36fc ambiguity | The question wording also fits a second Hitachi Hada Crie model. Labels unchanged; recorded as a validity limitation. |
| Time record | Wall clock written honestly: about 11 hours from repository start to Stage 8 registration, with no separate effort ledger and AI assistance throughout. The work continues on the minimum plan (E1, E2, final test, report). |

**After the experiments (user):**

| Area | Decision |
|---|---|
| E2 | Distractor removal without backfill, with a no-op when B's top 5 hold no anchor chunk. Kept after the user's second review changed E1's branch to `degrades / mixed_gain_with_regression`. |
| Selected approach | **E1 (product-coherent selection)**. On dev: A 0.90 vs 0.85, H@5 0.89 vs 0.78, G 0.98 vs 0.93, wrong-identity answers 0 vs 2. Known risk: a wrong anchor (1 of 10 on dev). |
| Final test | B, NR, E1 and E2 on the 20 test questions, run once and with no tuning afterwards. The second review uses the dev triggers. Protocol: [`analysis/final_test_protocol.md`](../analysis/final_test_protocol.md). |

## Packaging and presentation (after the final test)

**Decisions (user):**

| Area | Decision |
|---|---|
| Source evidence in the deliverable | **Evidence snapshot of the records the evaluation uses** ([`evaluation/evidence_snapshot/`](../evaluation/evidence_snapshot/)): 406 sources and 482 chunks (2.2 MB), covering the gold evidence of the 30 questions, every saved run's 10 candidates, selections and packet segments, and the metric adapter checks. Documents and chunks are copied byte for byte. Records are minimised: the raw Amazon line, including reviewer IDs, is replaced by `parent_asin`/`asin` plus the SHA-256 of the original corpus line. `scoring.Visibility` falls back to the snapshot when `data/` is absent. Scores recomputed from the snapshot are byte-identical to those from the full data, for dev, E1, E2, the final test and the sanity suite. The full corpus is still rebuilt from checksum-verified sources; the dataset has no explicit redistribution licence. |
| Presentation repo | A new private repo `aimultiple-rag-investigation` holding the full project with its git history preserved (the pre-registration commits remain timestamp evidence), plus static figures and a single-file HTML results page. |
| Clean-environment check | A full reproduction from a fresh clone (download, rebuild, scoring, no generative calls) before delivery; the measured runtimes go into the report. |
| Next experiment | **An oracle-anchor diagnostic (proposed, not run).** The design is from GPT 6's report ([next-experiment-research-report-tr.md](next-experiment-research-report-tr.md)): E1 against E1 with the anchor replaced by the target `parent_asin`, on 8 new product-disjoint questions (4 active, 4 controls), 3 repeats each, primary endpoint C_target. The user's decision added our offline pre-check: compare the T, C and B packets before any generation and fix in advance how "T = B" and "T new" are read. No conflict with earlier decisions: the spent test is not reused, and E1 stays frozen. |
| Exploratory observation | Included and labelled post-hoc (user decision). On the saved traces, the correct anchor would select exactly B's 5 nearest in all 4 wrong-anchor cases, and both E1 test losses are wrong-anchor cases. Computed by `scripts/oracle_anchor_precheck.py` from recorded candidates only; no score changed and nothing tuned. |
| Additional figures | Eight more figures, each chosen by the user from a candidate gallery: paired win/tie/loss (fig10), dev → test (fig11), packet composition (fig12), the anchor diagnostic (fig13), citation behaviour (fig14), answer status and length (fig15), tokens and latency (fig16), and the bootstrap (fig17). They are added to the report and to a new "Deeper analysis" section of the results page; the existing figures and the page layout are unchanged (the proposed title rewrites and restructuring were not adopted). Afterwards the user asked for the README to walk through the figures: it now tells the project in eight figures with short explanations, and the other nine sit in a collapsible section. All are computed from saved files with no new model call. |
| Exploratory bootstrap | **Included, labelled exploratory** (user decision). It deviates from the metric spec, which reports no confidence intervals: a question-level bootstrap of the paired test differences in A (10,000 resamples, seed 42; `analysis/exploratory_bootstrap.json`). It was added after the test, during packaging, changes no score or conclusion, and is presented as resampling variability on a purposive set, not as population confidence intervals. |
| Final check fixes | **Fix everything found** (user decision). The H1, H3 and H4 challenge criteria are relabelled as written after the test (only H2's falsifiers were registered), and REPORT §21, renamed "Limitations and incomplete work", states it. The wall clock is corrected to about 13 h from the git timestamps. Four number statements are corrected, the Xiong et al. 2021 link is added, and the `git restore` note is limited to git clones. |
| Git history in the ZIP | **Add `git-history.bundle`** (user decision): a `git bundle` of the full history, appended to the ZIP next to the `git archive` tree, so reviewers can check that registrations precede runs without access to the private repository. |

## AI assistance disclosure

- The Stage 1 technology research report and the Stage 2 data research report were generated with
  GPT 6 at the user's request ([stage 1](stage1-research-report-tr.md),
  [stage 2](stage2-data-research-report-tr.md)).
- The 50+20 language audit labels were assigned by Claude, not by an independent human annotator.
- The Stage 3–4 integrated research report (including the RAG-P1 / NR-P1 prompt templates used
  verbatim) was generated with GPT 6 ([stage 3–4](stage3-4-integrated-research-report-tr.md)).
- The Stage 5 evaluation-dataset report was generated with GPT 6
  ([stage 5](stage5-evaluation-dataset-research-report-tr.md)). All 30 evaluation questions and their
  draft gold were written by Claude from the canonical records; the user performed the blind second
  pass, using Codex as an assistant at one point.
- The Stage 8 report was generated with GPT 6 ([stage 8](stage8-hypothesis-research-report-tr.md)); the trace diagnosis, hypothesis cards and E1 pre-registration were written by Claude from the dev records and decided by the user.
- The Stage 6–7 report was generated with GPT 6 ([stage 6–7](stage6-7-evaluation-baseline-research-report-tr.md)).
  The metric spec, rubric, scorer, sanity suite and baseline runner were written by Claude; model
  answers will be judged first by Claude and second-reviewed by the user.
- The task breakdown was reviewed with Codex.
- Verification of the report, the data profiling, and the code in this repository were produced
  with Claude Code (Claude Opus 5.5); every decision above was confirmed by the user.
