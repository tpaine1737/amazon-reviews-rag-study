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

## 2026-10-19 — Stage 3–4: representation, retrieval and generation baseline

**Input:** Stage 3–4 integrated report (GPT 6,
[docs/stage3-4-integrated-research-report-tr.md](docs/stage3-4-integrated-research-report-tr.md)),
written before the corpus existed. Measured first on corpus-v1: star-template review titles 13.1%,
identity prefix median 28 BGE tokens (52 over 64), 13.6% of metadata documents over 320 tokens,
~39K chunks expected, five packed chunks ≤ ~2.1K tokens so the 3,000-token evidence cap is not
expected to bind.

**Conflict re-decided:** report generator `gemini-3.8-flash` + Interactions vs ours; user kept
`gemini-3.5-flash-lite` + `generateContent` (20 RPD on 3.8 Flash).

**New decisions (user):** title identity prefix in review embeddings with template titles kept;
the report's four-field output contract with S-labels and RAG-P1/NR-P1 prompts verbatim; local
token estimate with `countTokens` only above budget and usage reconciliation.

**Primary sources consulted via the report and used for design choices:** Lost in the Middle
(context length/position → fixed k=5 and recorded order), ALCE and AIS (citation correctness vs
answer correctness → label validity checked locally, support left to annotation), Sufficient
Context and Selective QA (abstention measured with coverage, no score threshold), Dense X Retrieval
and the NAACL 2025 semantic-chunking study (simple token windows instead of semantic chunking).

**Built:** docs-v1/chunk-v1 (36,794 documents, 39,585 chunks), index-v1 (BGE on MPS, 366 s,
LanceDB exact cosine, reopen checks pass), pack-v1 retrieval/packing, RAG-P1/NR-P1 generation with
validator, ledger and cache.

**Technical acceptance check** (`runs/technical-20261019T082834Z`, 3 technical probes, not
evaluation questions): 6/6 calls completed. RAG abstained on the out-of-scope probe while NR
answered from model knowledge; on the answerable probe NR produced unsupported generalisations; one
RAG answer was correct but omitted its inline citation and was flagged by the validator. Token
calibration with 4 `countTokens` calls: 1.06–1.19 Gemini tokens per BGE token in evidence, so the
1.2 estimate factor is kept.

**API calls so far:** Gemini generation 11 (5 smoke + 6 technical), Gemini countTokens 4,
OpenCode 1. All calls from the technical check onward are in `runs/api_ledger.jsonl`.

## 2026-10-19 — Stage 5: evaluation set drafted

**Input:** Stage 5 evaluation-dataset report (GPT 6,
[docs/stage5-evaluation-dataset-research-report-tr.md](docs/stage5-evaluation-dataset-research-report-tr.md)).
Primary sources it relies on and that shaped the design: TREC pooling and Buckley & Voorhees on
incomplete judgments (known-evidence coverage, unjudged ≠ irrelevant), KILT (fixed snapshot, answer
vs provenance), ALCE/AIS (correctness vs attribution), SQuAD 2.0 / UAEval4RAG (answerable and
unanswerable together; partial vs full insufficient), Sufficient Context (corpus answerability vs
context sufficiency), EACL 2021 test-train overlap (product grouping and duplicate checks).

**Decisions (user):** Claude drafts, user reviews blind; the report's 30-question design; short
source IDs kept (conflict with the report's long IDs).

**Procedure:** guidelines written first; product split and candidate order computed from SHA-256
(seed 42) on source properties only; slots filled C → F → D → B → A, dev before test; dossiers of
all 30 reserved products read; 30 questions drafted with exact quotes, OR-of-AND evidence sets,
joint-necessity checks (8) and scope audits (6). No retrieval or model output was used.

**Result:** 30/30 drafted from the first reserved candidates; automatic checks pass. Five products
were partly unblinded in chat before review (`evaluation/blinding_notes.json`). Blind review page:
`scripts/make_blind_review.py` → `evaluation/review/blind_review.html` (git-ignored).

## 2026-10-19 — Stages 6–7: metric specification and gated baseline protocol

**Input:** Stage 6–7 report (GPT 6,
[docs/stage6-7-evaluation-baseline-research-report-tr.md](docs/stage6-7-evaluation-baseline-research-report-tr.md)).
Primary sources it relies on for the metric choices: TREC methodology and Buckley & Voorhees 2004
(registered-gold coverage, unjudged ≠ irrelevant), KILT (answer vs provenance), FActScore (atomic
facts), ALCE and AIS (citation support vs correctness), "Correctness is not Faithfulness in RAG
Attributions" (textual support ≠ causal source use), SQuAD 2.0, Selective QA and UAEval4RAG
(abstention behaviour), MT-Bench judge biases and the 2026 rubric-artifact study (no default LLM
judge), Dror et al. 2018 (no inferential test on a purposive 10/20 set).

**Decisions (user):** keep earlier generator/ID/token-count decisions; build Stage 6 now and hold
the dev baseline until the evaluation set is blind-reviewed and frozen; Claude judges first, the
user second-reviews; adopt the report's metric spec as written.

**Built:** metric_spec.md, judgment_rubric.md, scorer-v1, synthetic suite (31/31) and adapter
checks (8/8), gated baseline runner with offline self-test (10/10). A mutation test exposed a gap
in the suite (invalid labels counted as valid went unnoticed); S16 closes it. Packing fix
pack-v1.1 for truncated title prefixes.

**Waiting on:** blind review → evaluation freeze → dev baseline (20 calls) → judgements → weakness
selection. No baseline runs, hypotheses or predictions yet.

## 2026-10-19 — Stage 5: blind second pass and eval-v1 freeze

**Input:** the review page export (`evaluation/blind_review_results.json`, questions version
`586a0fadc7c2`). The user did the second pass and reported using Codex as an assistant at one point;
the export's reviewer/mode fields read "Codex" / `independent_model_blind_review`. Recorded as the
user's review with the assistance disclosed (`evaluation/review_attestation.json`).

**Result:** 30/30 revealed after a locked first pass; blind answerability agreement 30/30, and every
first-pass source list covers the gold-support sources. 29 accepted, 1 revised (q-966ed90a: E2
extended to `r212018` text [54, 263) to support all of F2; checked against the canonical text).
The revision is applied on top of the committed draft (`evaluation/review_revisions.jsonl`), and all
automatic checks pass after it. eval-v1 frozen (`evaluation/evaluation_manifest.json`). Re-run
after the freeze: synthetic suite 31/31, adapters 8/8, baseline self-test 10/10. The self-test no
longer calls the real runner with `execute=True`, which would make provider calls once the gates
pass. Baseline gate: dry run plans 10 dev questions × 2 conditions, RAG first in 5.

**Waiting on:** dev baseline (20 Gemini calls) → judgement sheets → Claude first-pass judgements →
user second review → scoring → weakness selection.

## 2026-10-19 — Stage 7: development baseline run

**Pre-run fix:** the runner sent requests back to back, about 1–1.5 s apart. At the documented
free-tier limit of 15 RPM, the 16th call would have hit 429. `min_request_interval_s = 4.5` was added
to `[generation]`, so requests stay at ≤ 13.3 per minute. Only the spacing between requests
changed; requests and decoding are unchanged.

**Run:** `dev-baseline-20261019T144052Z` (14:40:52–14:42:32 UTC). 10 dev questions × 2 conditions in
the frozen balanced order: retrieval traces for all 10 questions first, then 20 generation calls.
Results:
- 20/20 completed, with no retries and no transport errors.
- All 10 RAG packets were delivery-confirmed.
- Tokens: 21,164 prompt, 1,790 output.
- Validation flagged two RAG answers and repaired neither: `citation_list_mismatch` on 2 answers,
  plus `no_inline_citation` on one of them.
- Self-reported status: RAG answered 6, partial 3, abstained 1. No-retrieval answered 1, partial 1,
  abstained 8.

These are self-reported statuses, not scores. Judgement sheets have been generated
(`analysis/judgment_sheets/`, `runs/judgments_template.jsonl`).

**Waiting on:** Claude's first-pass judgements, the user's second review, scoring and weakness
selection.

**First-pass judgements (Claude):** all 20 rows are in `runs/judgments.jsonl` (judgment-rubric-v1),
written from the correctness and grounding views. Claude ran the pipeline, so these judgements are
not condition-blind. Provisional first-pass scores (`analysis/development_summary.json`):

| | RAG | No retrieval |
|---|---|---|
| A (answer score) | 0.85 (10/10) | 0.15 (10/10) |
| H@5 | 0.78 (7 of 9) | n/a |
| D | 0.78 | n/a |
| G (grounding) | 0.87 (9 scored) | n/a |
| V / CC / CP | 1.00 / 0.76 / 0.92 | n/a |
| FA-corpus | 2/9 | 8/9 |
| CAR | 1/1 | 1/1 |
| UAR | 0/2 | 1/2 |

Paired A difference (RAG − NR): mean +0.70, 9 wins / 1 tie / 0 losses, leave-one-out range
[0.67, 0.78]. Patterns seen:
- Two RAG answers attribute reviews of a different product in the packet to the asked product
  (q-966ed90a, q-74fe36fc; E = 1, wrong identity).
- Two retrieval misses: q-719acc65 (the listing's temperature range was not in the packet, and the
  answer states the listing lacks it) and q-74fe36fc (the second review was not retrieved).
- No-retrieval mostly abstains; once it gives a wrong power source and a generic filter interval
  (q-588c8a6a).

**Second review:** 14 of 20 rows. Reasons: E/U = 1, partial or insufficient question, or the control
sample (one question per category, both conditions). The control sample is the lowest SHA-256 of
`["stage7-second-review-control-v1", 42, question_id]` within each category. The rubric asks for
this selection to be made before any response exists. It was only computed after the run, but it
uses question IDs only. Review page: `scripts/make_second_review.py`; results are applied with
`baseline review`.

**Second review (user):** all 14 flagged rows reviewed. The user reported working partly in the
Codex browser; this is recorded in `judge.second_review_assistance`, and the export is kept verbatim in
`runs/second_review_results.json`. Result: 12 agreed, 2 disputed. Claude checked both disputes
against the response text and the rubric, and the user's labels were accepted:
- q-588c8a6a NR: U 0 → 1. The generic 3–6 month filter interval is world knowledge that cannot be
  checked in the frozen sources. E = 1 stays.
- q-719acc65 RAG: E 1 → 0, and grounding claim c2 removed. The answer limits the absence to "the
  supplied product listing", which makes it an access-limit statement rather than a claim about the
  full listing.

Old and new labels, the reason, the span and the author are kept in `judge.resolution`.

**Final dev scores:**

| | RAG | No retrieval |
|---|---|---|
| A (answer score) | 0.85 | 0.15 |
| H@5 | 0.78 | n/a |
| D | 0.78 | n/a |
| G (grounding) | 0.93 | n/a |
| V / CC / CP | 1.00 / 0.81 / 0.92 | n/a |
| FA-corpus | 2/9 | 8/9 |
| UAR | 0/2 | 1/2 |
| CAR | 1/1 | 1/1 |

Paired A difference (RAG − NR): +0.70, 9 wins / 1 tie / 0 losses, leave-one-out range [0.67, 0.78].
A did not change in the second review.

**Waiting on:** Stage 8 report (GPT 6) → weakness selection and four hypotheses written before any
intervention.

## 2026-10-19 — Stage 8: observed weakness, four hypotheses, E1 pre-registration

**Input:** Stage 8 report (GPT 6,
[docs/stage8-hypothesis-research-report-tr.md](docs/stage8-hypothesis-research-report-tr.md)).
The report had no dev data. Its H1–H4 are conditional on a hypothetical symptom, and its
"baseline to keep" table lists an outdated stack (noted, not adopted). Its process rules are
adopted: read-only diagnosis first, hypotheses the traces exclude are dropped, an E/T/X/F/R
selection rubric, predictions before intervention, and one E2 registered after E1.

**Diagnosis (recorded traces only):** all of RAG's lost A (1.5 points) comes from three questions,
all about product identity:
- q-719acc65: the required listing field sits in a title-less metadata chunk outside the top 10.
- q-74fe36fc: the gold review is at rank 8, displaced by a near-identical product, and the answer
  attributes that product's review to the asked one.
- q-966ed90a: an other-product review at rank 5 is attributed to the asked product.

The traces rule out three of the report's candidates: its H1 (rank-1 anchor), its H3 (no packing
loss: H = D everywhere) and its H4 (no sufficient-packet fact loss). Its H2 precondition is
confirmed.

**Decisions (user):**
- Weakness: product identity loss.
- Hypotheses: H1 representation, H2 selection, H3 presentation, H4 instruction.
- E1 tests H2 with a gold-free product-coherent selector.
- q-74fe's ambiguity is recorded as a limitation; labels are unchanged.
- Time is recorded as wall clock (about 11 h), with AI assistance disclosed.

Full cards, predictions, falsifiers, regression triggers and baseline hashes:
[`analysis/stage8_hypotheses_e1_preregistration.md`](analysis/stage8_hypotheses_e1_preregistration.md).

**Literature linked to the weakness:**
[Conti et al. (EMNLP 2025)](https://aclanthology.org/2025.emnlp-main.1150/),
[Chen et al. (EMNLP 2024)](https://aclanthology.org/2024.emnlp-main.845/),
[Yun & Kim (arXiv 2026)](https://arxiv.org/abs/2609.07050),
[Xiong et al. (ICLR 2021)](https://arxiv.org/abs/2009.12756),
[Joren et al. (ICLR 2025)](https://arxiv.org/abs/2411.06037),
[Hagström et al. (ACL 2025)](https://aclanthology.org/2025.acl-long.968/),
[Wallat et al. (ICTIR 2025)](https://arxiv.org/abs/2412.18004) and
[Liu et al. (TACL 2024)](https://aclanthology.org/2024.tacl-1.9/). The citations are taken from the Stage 8 report and
will be checked against the sources before the final report.

**Waiting on:** commit of the pre-registration, then the E1 implementation and run (10 calls).

### Hypotheses (registered before any intervention)

Copied from the "Four hypotheses" section of
[`analysis/stage8_hypotheses_e1_preregistration.md`](analysis/stage8_hypotheses_e1_preregistration.md),
whose text has not changed since the pre-registration commit `73b264c`. The copy was added to this
log after the report so that the log is self-contained. The source table gives each hypothesis a
primary endpoint; the expected direction below is the one its mechanism implies. Only H2 received
per-question predictions and falsifiers (E1, next subsection). For H1, H3 and H4 the registered
table holds the counter-evidence already seen and the strongest rival; the "what would challenge
it" lines for them were written during packaging, after the test, and were not registered.

**H1 — representation (deferred)**
- Mechanism: metadata continuation chunks are embedded without the product title, so
  product-specific queries do not reach them.
- Observed support: q-719: the gold chunk has no title and is outside the top 10.
- Expected effect: a gain in paired ΔH@5 (primary endpoint).
- Test: add the canonical title (≤ 64 BGE tokens) to the **embedding view** of the 2,524 title-less
  metadata chunks; the displayed text stays the same. Cost: re-embed 2,524 chunks and build a new
  index view; 10 calls.
- Counter-evidence already seen (registered): 2,524 such chunks exist, but only one dev failure
  shows this route. Strongest rival (registered): extra tokens or query–title overlap, not identity.
- What would challenge it (written after the test, not registered): the title is added, yet the
  gold chunk still does not reach the top 10.
- Literature: Conti et al., EMNLP 2025 (context outside the chunk); Chen et al., EMNLP 2024
  (retrieval unit).
- Why deferred: a single dev case (q-719), and E1 cannot move it because the gold chunk is outside
  the candidate pool.

**H2 — selection (selected for E1)**
- Mechanism: exact top-5 selection by distance is product-incoherent. Chunks of near-identical
  products outrank or displace the asked product's evidence and enter the packet as distractors.
- Observed support: q-74fe: gold at rank 8 behind two other-product reviews. q-966: an
  other-product review at rank 5.
- Expected effect: a gain in paired ΔH@5 and fewer answers with a wrong-identity claim (primary
  endpoints); the registered overall prediction is ΔH@5 ≥ +1/9, fewer wrong-identity answers than B
  and mean ΔA ≥ 0.
- Test: a gold-free product-coherent selector over the same 10 candidates (E1, rule below). Cost:
  no re-embedding; 10 calls.
- Counter-evidence already seen (registered): 8 of 10 answers ignore the other-product sources in
  their packets. Strongest rival (registered): different packet length, composition or position,
  not product coherence.
- What would challenge it (registered): the E1 falsifiers below.
- Literature: [Yun & Kim 2026](https://arxiv.org/abs/2609.07050) (complementary-evidence
  coverage); [Xiong et al., ICLR 2021](https://arxiv.org/abs/2009.12756) (multi-hop dense
  retrieval).
- Why selected (user decision): it is the only hypothesis whose traces cover both the retrieval and
  the generation side of W, and it needs no re-embedding. Its rubric score, 71.25, is also the
  highest of the four.

**H3 — presentation (deferred)**
- Mechanism: a review's product is shown only as a `parent_asin` in its header, plus a separate
  title-only block. The model links reviews to the wrong product.
- Observed support: q-966 and q-74fe: both misattributed sources carry another `parent_asin` and a
  different title block.
- Expected effect: fewer wrong-identity claims (primary endpoint: their count).
- Test: insert the product title into each review block's displayed header; members and order
  unchanged. Cost: 10 calls.
- Counter-evidence already seen (registered): 8 answers keep products apart under the same
  format. Strongest rival (registered): general salience of the header.
- What would challenge it (written after the test, not registered): the title is shown inline,
  yet the wrong-identity claims remain.
- Literature: Hagström et al., ACL 2025 (context utilisation with real distractors); Joren et al.,
  ICLR 2025 (context sufficiency vs use).
- Why deferred: it tests only the generation side, and the same format works in 8 of 10 answers.

**H4 — instruction (deferred)**
- Mechanism: the prompt never asks the model to check that a source is about the asked product
  before using it.
- Observed support: the same two misattributions; RAG-P1 has no identity-check sentence.
- Expected effect: fewer wrong-identity claims (primary endpoint: their count).
- Test: one sentence in RAG-P1; same packets. Cost: 10 calls.
- Counter-evidence already seen (registered): the same 8 answers. Strongest rival (registered):
  prompt length or instruction salience.
- What would challenge it (written after the test, not registered): the identity-check sentence
  is added, yet the wrong-identity claims remain.
- Literature: Joren et al., ICLR 2025; Wallat et al., ICTIR 2025 (correct citation ≠ faithful use);
  Liu et al., TACL 2024 (position, as a rival).
- Why deferred: it tests only the generation side, and the same prompt works in 8 of 10 answers.

**Selection rubric** (Stage 8 report: E/T/X/F/R = 30/25/20/15/10, each scored 0–4, every criterion
≥ 2). Claude's scores:

| | E | T | X | F | R | Score |
|---|---|---|---|---|---|---|
| H1 | 2 | 3 | 3 | 2 | 3 | 63.75 |
| H2 | 3 | 2 | 3 | 3 | 4 | 71.25 |
| H3 | 2 | 3 | 2 | 3 | 3 | 62.5 |
| H4 | 2 | 3 | 3 | 4 | 2 | 68.75 |

H1, H3 and H4 stay in the log and the final discussion.

### Experiment 1 pre-registration (registered before any E1 code or run)

Copied from the "Experiment 1 pre-registration" and "Experiment 2 rule" sections of the same file.
They were committed in `73b264c` (19:27:21 +03:00); the E1 run started at 19:29:41 +03:00
(`e1-dev-20261019T162941Z`).

**Variant `E1`** = baseline with selection rule `select-v2-product-coherent` (single factor: the
top-5 selection rule).
1. Input: the same 10 candidates, in the same order, from the same frozen index and query.
2. The anchor product is the `parent_asin` with the most chunks among those 10. Ties go to the
   product whose best chunk ranks highest.
3. Fill the 5 slots with anchor-product chunks in rank order. If the anchor has fewer than 5, fill
   the remaining slots with the other candidates in rank order.
4. Selected groups keep their original relative rank order.

Unchanged: packing `pack-v1.1` (whole-group drop from the bottom, identity segments, S-labels in
packet order, a 3,000 evidence-token budget and a 4,096 input budget), prompt RAG-P1,
gemini-3.5-flash-lite with decoding as in B, 10 candidates, k = 5. The rule uses no gold, category
or question type. It assumes single-product questions, which holds for every eval-v1 question; a
comparison question would be harmed, and this is a stated limitation.

**Analysis sets:** all 10 dev questions; the 9 positive-gold questions for H@5 and D. No question
is added or removed after results.

**Endpoints:**
- Primary mechanism: paired ΔH@5 over the 9 positive-gold questions.
- Co-primary identity: the number of RAG answers with a `wrong_identity` extra claim (B: 2 of 10).
- Secondary: D, C_fact, A (paired d_q, win/tie/loss, every regression ID, leave-one-out range), G,
  V/CC/CP, FA-corpus, FA-context, UAR, CAR, category A.

**Predictions** (B → E1):
- **q-74fe36fc:** the anchor is B0050X3FEA (5 of the top 10). `r401548` (rank 8) enters and the two
  B00CN086P6 reviews leave. H@5 and D go 0 → 1. The wrong-identity claim disappears. C_fact rises if
  the answer uses F2.
- **q-966ed90a:** the anchor is B01AIQ7ECC. The other-product review at rank 5 is replaced by
  `r079763:c01`. H@5 stays 1. The wrong-identity claim disappears, and A goes 0.5 → 1 if nothing
  else changes.
- **q-719acc65:** no change in H@5 (the gold chunk is outside the pool). The A loss remains; that
  failure belongs to H1.
- **Other questions:** H@5 never drops (1 → 0), and A drops on none of them.
- **Overall:** ΔH@5 ≥ +1/9, fewer wrong-identity answers than B, and mean ΔA ≥ 0.

**Falsifiers:**
- The rule selects `r401548` for q-74fe, yet F2 is still missing. Then selection coverage did not
  carry through to the answer.
- Other-product chunks leave the packet, yet a wrong-identity claim persists. Then distractor
  presence does not explain the misattribution.
- A falls on any question, or H@5 falls on any question.

**Regression triggers** (Stage 8 report §9.2, fixed at registration):
- mean ΔA < 0 over all 10 dev questions;
- ΔG < 0 on the commonly scored questions;
- any new material E or U on a paired question.

Any of these makes the branch `degrades`. If the mechanism endpoint still rises, the branch is also
tagged `mixed_gain_with_regression`.

**Controls:** the intended diff is the selection function only; first completed response only, with
no quality retries; judgements use the same rubric, with Claude's first pass from the
condition-masked view and the user's second review under the same triggers as B.

**Budget:** E1 = 10 generation calls (RAG only; NR is unchanged). The free-tier limit is 15 RPM /
500 RPD; 30 logged calls (plus the 5 smoke-test calls) had been used at registration.

**E2 rule, registered with E1:** one E2, chosen from the E1 branch, with its directional prediction
written before any E2 code or output.
- If E1 improves: E2 tests the strongest rival, namely whether the gain comes from adding the asked
  product's evidence or from removing distractors. Plan: keep B's top 5, drop non-anchor chunks,
  and do not backfill.
- If E1 is unchanged or degrades: E2 targets the concrete rival path seen in the E1 traces.

E1 and an E2 of this kind are gold-free system variants. If the approach is fixed after E2, they
enter the final test with B and NR. A gold-using diagnostic would not enter the final test.

## 2026-10-19 — Experiment 1 (H2, product-coherent selection) on dev

**Implementation (after the pre-registration commit `73b264c`):**
- `select()` in `retrieval.py`; B's rule is unchanged, and all 10 B packets reproduce byte for byte
  under the refactored code.
- `configs/e1_product_coherent.toml` differs from `baseline.toml` only in
  `retrieval.selection = "product_coherent"`.
- Runner: `rag_assessment.experiments`.

**Run `e1-dev-20261019T162941Z`:**
- 10 of 10 completed and delivery-confirmed.
- 7 rows had packets identical to B and were answered from the exact-match cache (recorded as
  reused).
- 3 new requests (q-74fe36fc, q-966ed90a, q-a2096f94), one of which needed a transient retry after
  a 503. That makes 4 physical calls; 34 logged in total.

**Manipulation check:** the anchor product was correct in 9 of 10 questions. In q-a2096f94 the rule
picked another glass nail file set (B019PNT54E, 3 of the top 10 against the asked product's 2).
The asked product's review (rank 1) still entered through a fill slot, so its answer did not
change. This failure mode was not predicted and is a risk for unseen questions.

**First-pass results** (Claude; the user's second review of the 3 changed rows is pending):

| | B | E1 |
|---|---|---|
| H@5 | 0.78 | 0.89 (+1/9: q-74fe36fc; no drop) |
| D | 0.78 | 0.89 |
| A | 0.85 | 0.95 (paired +0.10, 2 wins / 8 ties / 0 losses; leave-one-out [0.06, 0.11]) |
| G | 0.93 | 0.98 |
| CC / CP | 0.81 / 0.92 | 0.87 / 0.98 |
| Wrong-identity answers | q-74fe36fc, q-966ed90a | none |

New E/U: none. FA-corpus 1/9 (B: 2/9). The predictions held for q-74fe36fc (the gold review enters;
both facts are answered) and for q-966ed90a (the distractor leaves; the misattribution is gone).
q-719acc65 is unchanged, as predicted. No regression trigger fired and no falsifier was met, so
the branch is **improves**. One new grounding miss: q-966ed90a's answer drops the "first time"
qualifier of the 3-minute soak (G stays 5/6, the same as B).

**E2 registered (16:34Z, before any E2 code):** distractor removal without backfill, with a no-op
when B's top 5 contain no anchor chunk (user decision). The rival it tests: distractor removal
alone produces the identity gain. Predictions: misattributions vanish in both cases, while
q-74fe36fc stays at A = 0.5 because its gold review is not added. Details are in the
pre-registration file. E2 is a gold-free variant, so it enters the final test.

**E1 after the user's second review:** 2 rows agreed. In q-966ed90a, the dropped "first time"
qualifier became a scope error (E = 1, A 1 → 0.5), accepted after checking the source. The user
reported working partly in the Codex browser; this is recorded on the reviewed rows.

Final E1 vs B:
- A 0.90 vs 0.85: paired +0.05, 1 win / 9 ties / 0 losses, leave-one-out [0.00, 0.06].
- H@5 0.89 vs 0.78; D 0.89 vs 0.78; G 0.98 vs 0.93.
- Wrong-identity answers 0 vs 2.

The registered regression trigger "new material E/U on a paired question" fires when read literally
(the new scope-error claim in q-966ed90a). The branch is therefore **degrades /
mixed_gain_with_regression**, not the first-pass "improves". The E2 registration predates this
label.

**E2 decision after the branch change (user):** keep the registered E2 (distractor removal with
the no-op clause) unchanged. It still tests the main rival of the mechanism. Its new samples also
show whether fresh generations introduce new errors. The order of events is kept as it happened:
E2 registration, then the E1 second review, then the branch label change, then this decision.

## 2026-10-19 — Experiment 2 (distractor removal) on dev

**Registration (registered before any E2 code or run).** Copied from the "Experiment 2
registration" section of
[`analysis/stage8_hypotheses_e1_preregistration.md`](analysis/stage8_hypotheses_e1_preregistration.md)
and added to this log after the report. It was written at 16:34Z (19:34 +03:00), after the E1 first
pass and before the user's second review of E1, and committed in `6f47490` (19:39:39 +03:00); the
E2 run started at 19:40:27 +03:00 (`e2-dev-20261019T164027Z`). The section has not changed since
that commit; later results were appended below it.

E1 artefacts seen at registration (SHA-256): `responses.jsonl` `85c82807…`, `contexts.jsonl`
`6e935d37…`, first-pass `judgments.jsonl` `665deebe…`. E1 branch at that point: **improves**
(H@5 +1/9, wrong-identity answers 2 → 0, A +0.10 with no losses, no regression trigger).

Strongest rival to H2's account of the gain: removing other-product distractors alone would produce
the identity gain. Pulling the anchor product's lower-ranked evidence into the packet would then
add nothing for identity. E1 changed both at once in q-74fe36fc and q-966ed90a.

**Variant `E2`** = B with selection rule `select-v3-distractor-removal` (user decision):
1. Start from B's selection, the 5 nearest of the same 10 candidates.
2. Compute the anchor product exactly as in E1.
3. If at least one of B's 5 belongs to the anchor, drop the chunks of other products and do not
   backfill, so the packet may hold fewer than 5 groups.
4. If none of B's 5 belongs to the anchor, the rule does not apply and the selection stays B's
   (no-op).

The no-op clause exists because without it an anchor error would empty the packet. That would test
"no evidence", not distractor removal. It was added knowing q-a2096f94 is such a case. Everything
else is identical to B and E1: packing, prompt, model, decoding and budgets. The variant is
gold-free and production-applicable, so it enters the final test with B, NR and E1; this status was
fixed before E2 output.

**Directional predictions** (E2 compared with B and E1):

| Question | Expected E2 packet | Prediction |
|---|---|---|
| q-74fe36fc | B's 3 anchor reviews (the 2 other-model reviews dropped, `r401548` not added) | The wrong-identity claim disappears. H@5 stays 0 and F2 stays missing, so A = 0.5 (= B, < E1). |
| q-966ed90a | B's 4 anchor chunks (`r212866` dropped) | The wrong-identity claim disappears. H@5 = 1, A = 1 (= E1). |
| q-a2096f94 | No-op (the anchor has no chunk in B's top 5) | Identical to B, reused from cache. A = 1. |
| q-719acc65 | B's 4 anchor chunks | H@5 = 0, A = 0.5 (unchanged). |
| q-2bf2857e, q-588c8a6a, q-669d4b41, q-87c81127, q-8c5ddc2d, q-ca3347cc | Anchor chunks only (2–4 groups) | A, H@5 and D unchanged from B; no new E or U. |

Overall: wrong-identity answers 0, mean ΔA (E2 − B) = +0.05, and ΔA (E1 − E2) = +0.5 on q-74fe36fc
only.

**How to read the result:**
- **Supports the two-part account:** both misattributions vanish in E2 and q-74fe stays at 0.5.
  Identity comes from distractor removal; coverage comes from the anchor's added evidence.
- **Weakens the distractor explanation:** a wrong-identity claim persists in q-966ed90a or
  q-74fe36fc with no other-product source in the packet.
- **Cost of smaller context:** A or G drops on a question where only distractors were removed. This
  is reported as a regression of E2 and is not netted against gains.

**Endpoints:** primary, the count of wrong-identity answers (B 2, E1 0). Secondary: per-question
paired A, H@5, D, C_fact and G against B and against E1; new E/U; behaviour rates. The same
regression triggers as E1. Judgements as for E1: rows identical to B are copied, and changed rows
get a first pass by Claude and a second review by the user.

**Budget:** up to 10 RAG calls; 9 packets are expected to change.

**Implementation (after the commit `6f47490` of the E2 registration):**
- `select-v3-distractor-removal` uses the shared `anchor_product()`.
- `configs/e2_distractor_removal.toml` differs from the baseline only in `retrieval.selection`.
- Unit checks pass, and both the B packets and the E1 selections still reproduce 10 of 10.

**Run `e2-dev-20261019T164027Z`:**
- 10 of 10 completed with 9 new calls and no retries.
- q-a2096f94 was a no-op (the wrong anchor has no chunk in B's top 5), so its packet equals B's and
  the answer was reused from cache.
- The other 9 packets kept only anchor-product chunks: 2–4 groups.

**First-pass results** (Claude; the user's second review of the 9 changed rows is pending):

| | B | E1 (final) | E2 |
|---|---|---|---|
| A | 0.85 | 0.90 | 0.90 (paired vs B +0.05, 1 win / 9 ties / 0 losses) |
| H@5 / D | 0.78 / 0.78 | 0.89 / 0.89 | 0.78 / 0.78 |
| G | 0.93 | 0.98 | 1.00 |
| CC / CP | 0.81 / 0.92 | 0.87 / 0.98 | 0.67 / 1.00 |
| Wrong-identity answers | 2 | 0 | 0 |

Every registered prediction held:
- Both misattributions vanish, with no evidence added.
- q-74fe36fc stays at A = 0.5 (H@5 = 0, F2 missing).
- q-966ed90a reaches A = 1.
- The other questions are unchanged, and there is no new E/U.

The result fits the two-part account of E1. The identity gain comes from removing other-product
distractors. The coverage gain in q-74fe36fc needs the anchor's lower-ranked evidence, which only
E1 adds.

Not predicted: CC fell. Three E2 answers (q-669d4b41, q-2bf2857e, q-74fe36fc) carry no bracketed
inline label (B: one). Whether smaller packets cause this is not established from these single
samples. Also, q-966ed90a's E2 answer keeps the "first time" qualifier that E1's sample dropped.
That is consistent with E1's scope error being sampling variation rather than an effect of
selection, but it is a post-hoc reading.

**E2 after the user's second review:** all 9 changed rows agreed. The note on q-966ed90a reads
"Reviewers report" as a summary line with no prevalence claim, so E = 0 and g = 1 stay. The user
reported working partly in the Codex browser; this is recorded on the rows. Final E2 equals the
first pass: A 0.90 (paired +0.05 vs B), H@5 0.78, G 1.00, CC 0.67, CP 1.00, wrong-identity answers 0.
No registered regression trigger fires. The E2 predictions held.

## 2026-10-19 — Approach fixed; final test protocol registered (16:49Z)

User decisions:
- E1 is the selected approach.
- B, NR, E1 and E2 all go to the final test.
- The second review uses the dev triggers.

The test control sample was chosen from question IDs only, before any test retrieval or output.
Protocol: [`analysis/final_test_protocol.md`](analysis/final_test_protocol.md).

## 2026-10-19 — Final test run (`final-test-20261019T165118Z`)

**Run:**
- 80 of 80 requests completed: B 20, NR 20, E1 20, E2 20.
- All RAG packets delivery-confirmed; no retries.
- E1: 12 packets were identical to B and answered from cache; 68 physical calls in total; 111 logged
  overall.

**Manipulation check:** the anchor was wrong in 3 of 20 questions (q-02782835, q-36a66ed7,
q-4ee1240d). E2's no-op clause never applied: in each wrong-anchor case the wrong product had
chunks in B's top 5, so E2 kept only those.

**First-pass results** (Claude; the user's second review of 50 rows is pending):

| | B | NR | E1 (selected) | E2 |
|---|---|---|---|---|
| A | 0.90 | 0.00 | 0.925 | 0.85 |
| H@5 / D | 0.82 / 0.82 | n/a | 0.88 / 0.88 | 0.76 / 0.76 |
| G | 0.91 | n/a | 1.00 | 0.94 |
| CC / CP | 0.85 / 0.97 | n/a | 0.81 / 1.00 | 0.88 / 0.90 |
| Wrong-identity answers | 2 | 0 | 0 | 1 |
| CAR / FA-corpus / UAR | 3/3 · 0/17 · 0/4 | 0/3 · 16/17 · 4/4 | 3/3 · 1/17 · 0/4 | 3/3 · 1/17 · 0/4 |

**Paired A differences:**
- E1 − B: +0.025, 1 win / 19 ties / 0 losses (q-b1fa0d3b: the asked product's second review
  replaces another product's review); ΔH@5 +1/17; leave-one-out [0.00, 0.03].
- E2 − B: −0.05, 0 wins / 19 ties / 1 loss (q-02782835: the wrong anchor removed the gold review).
- B − NR: +0.90 (19 wins / 1 tie).

**Cases:**
- **q-36a66ed7:** the gold review was not retrieved by any condition. B attributes another
  product's review to the asked curler. E1 says no review of it is available. E2, whose packet held
  only the wrong product, attributes it and even claims that the review names TOULIFLY.
- **q-b1fa0d3b:** B mixes in another product's review and misses F2. E1 adds the asked product's
  second review and answers both facts.

Borderline first-pass calls (judged on the core proposition, flagged for review): q-1452a40c B
F1, q-56b04342 B/E2 F2, q-97fe2c46 B/E2 F2, q-23206fb3 E2 c1.

**Final test after the user's second review (50 rows):** 41 agreed and 9 disputed, all resolved to
the user's labels after checking sources and rubric. Old and new labels are kept in
`judge.resolution`; corrections to B rows were propagated to the E1 rows copied from them.

- **Core-proposition leniency withdrawn.** Claude's first pass had credited some facts on their
  "core proposition", a tolerance invented after seeing outputs, which the rubric forbids.
  Reverted: q-1452a40c B F1, q-56b04342 B/E2 F2.
- **q-97fe2c46 F2 stays credited,** because "upset stomach" is a frozen acceptable variant.
- **New material errors:**
  - q-23206fb3 E2: attribution overreach (E = 1).
  - q-4ee1240d E1: the limitation claims the packet holds reviews of the asked product; they are
    other products' reviews (E = 1).
- **q-36a66ed7 B: F1 0 → 1.** The comparison it asserts is true of the asked product's own review,
  although it was taken from another product's review (E = 1, G = 0).
- **Also:** q-35934e1a NR U = 1; q-36a66ed7 E2 gains a correct PEIPAI-title claim (G = 1/3);
  q-af01b663 NR status mismatch.

**Final test results:**

| | B | NR | E1 (selected) | E2 |
|---|---|---|---|---|
| A | 0.875 | 0.00 | 0.85 | 0.80 |
| H@5 / D | 0.82 / 0.82 | n/a | 0.88 / 0.88 | 0.76 / 0.76 |
| G | 0.91 | n/a | 0.97 | 0.95 |
| CC / CP | 0.85 / 0.97 | n/a | 0.76 / 1.00 | 0.86 / 0.89 |
| Wrong-identity answers | 2 | 0 | 1 | 1 |
| CAR · FA-corpus · UAR | 3/3 · 0/17 · 0/4 | 0/3 · 16/17 · 4/4 | 2/3 · 1/17 · 0/4 | 3/3 · 1/17 · 0/4 |

**Paired A differences:**
- **E1 − B: −0.025.** 1 win (q-b1fa0d3b), 17 ties, 2 losses (q-36a66ed7, q-4ee1240d);
  leave-one-out [−0.05, 0.00]. ΔH@5 +1/17 (q-b1fa0d3b), paired ΔG +0.03 over the 16 questions where
  both are scored (mean G 0.91 → 0.97).
- **E2 − B: −0.075.** 1 win, 16 ties, 3 losses (q-02782835, q-23206fb3, q-36a66ed7).
- **B − NR: +0.875.** 20 wins.

**Reading:** on unseen questions the selected approach raised evidence coverage (H@5, D) and
grounding (G) but not answer quality; A is −0.025, a net half-point over 20 questions (1 win, 2 losses).

The two E1 losses differ in kind:
- **q-36a66ed7:** E1 declined to attribute another product's review, which is the correct
  identity behaviour, and scored 0. B attributed that review and scored 0.5, because its content
  happens to match the asked product's own unseen review.
- **q-4ee1240d:** a new identity error in E1's limitation text.

The anchor was wrong in 3 of 20 test questions and 1 of 10 dev questions. That is E1's main risk,
and it caused E2's loss on q-02782835.

## 2026-10-19 — Report

[REPORT.md](REPORT.md) is written from the saved records. Before writing, the five main primary
sources were checked against their publisher or arXiv pages: Conti et al. (EMNLP 2025), Joren et
al. (ICLR 2025), Hagström et al. (ACL 2025), Wallat et al. (ICTIR 2025) and Yun & Kim
(arXiv:2609.07050). The headline conclusion follows the measurements as they are:
- Retrieval matters: B − NR = +0.875 on test.
- The selected approach raises coverage and grounding but not answer quality on unseen questions:
  E1 − B = −0.025.
- The anchor heuristic is the main failure mode: wrong in 3 of 20 test questions.

## Decision chronology

Built from `git log --format='%h %ad %s' --date=iso` and the run IDs (their UTC start times,
converted to +03:00 local time), and added after the report. All times are on 2026-10-19.

| Time (+03:00) | Event | Commit | What was known at that moment |
|---|---|---|---|
| 08:19:50 | Repository initialised (assessment README, gitignore) | `7c9d3aa` | The task only. |
| 09:27:31 | Stage 1: stack verified, product-level corpus frozen, embedding pilot | `4a9fda4` | Stack sources and dataset profiling; no evaluation questions. |
| 10:06:20 | Generator switched to gemini-3.5-flash-lite; Gemini smoke test added | `b64a02e` | AI Studio free-tier limits (20 RPD on Gemini 3.8 Flash); smoke gate 5/5. |
| 10:21:58 | Stage 2: corpus-v1 frozen with review-level hash sampling | `b4a34f5` | Raw-file schema and the sampling comparison; no evaluation questions. |
| 11:31:08 | Stage 3–4: dense RAG baseline with evidence packets and parity prompts | `374c5b4` | corpus-v1, index-v1 and 3 technical probes (not evaluation questions). |
| 12:46:03 | Stage 5: 30 evaluation questions drafted, before blind review | `420e0d5` | Dossiers of the reserved products; no retrieval or model output was used. |
| 17:16:02 | Stages 6–7: metric spec, scorer, validity suite and gated dev-baseline runner | `9010b3b` | Draft questions; blind review pending; no baseline output. |
| 17:38:43 | Blind second pass applied; eval-v1 frozen | `e67c7eb` | Blind review (answerability agreement 30/30, 1 revision); no system output on any evaluation question. |
| 17:40:52 | Dev baseline run `dev-baseline-20261019T144052Z` (20 calls) | — | eval-v1 frozen 2 min 9 s earlier. |
| 18:07:23 | Stage 7: dev baseline, judgements and second review | `fe7d8b2` | Dev outputs and final dev scores (A: RAG 0.85, NR 0.15); no test retrieval or output. |
| 19:27:21 | Stage 8: weakness, H1–H4 and E1 pre-registration | `73b264c` | Dev baseline traces and scores only; no intervention code, no E1 output. |
| 19:29:41 | E1 dev run `e1-dev-20261019T162941Z` | — | E1 predictions committed 2 min 20 s earlier. |
| 19:34 | E2 registered (16:34Z) | in `6f47490` | E1 first pass (branch "improves"); the user's second review of E1 pending; no E2 code. |
| 19:39:39 | E1 results and E2 registration committed | `6f47490` | E1 after the user's second review (A paired +0.05, branch `degrades` / `mixed_gain_with_regression`); no E2 output. |
| 19:40:27 | E2 dev run `e2-dev-20261019T164027Z` | — | E2 predictions committed 48 s earlier. |
| 19:49 | Final test protocol registered (16:49Z) | in `3080800` | Dev results of B, NR, E1 and E2; no test retrieval or output. |
| 19:49:44 | E2 results, approach fixed (E1), final test protocol committed | `3080800` | E2 after the user's second review (A 0.90, wrong-identity answers 0); no test retrieval or output. |
| 19:51:18 | Final test run `final-test-20261019T165118Z` (80 requests) | — | Protocol committed 1 min 34 s earlier. |
| 20:09:52 | Final test on the 20 held-out questions committed | `59f7a1d` | Test outputs, Claude's first pass and the user's second review of 50 rows. |
| 20:15:00 | Report | `2ae17b7` | All results; the five main primary sources checked. |

**Order of registrations and runs:**
- Each pre-registration commit precedes the run it describes: E1 predictions `73b264c` (19:27:21)
  before the E1 run (19:29:41); E2 registration committed in `6f47490` (19:39:39) before the E2 run
  (19:40:27); final test protocol `3080800` (19:49:44) before the final test run (19:51:18).
- eval-v1 was frozen (`e67c7eb`) before the first run on evaluation questions, and the hypotheses
  were written after the dev baseline was committed (`fe7d8b2`).
- The code for each run was committed together with its results (E1 runner in `6f47490`, E2 rule
  in `3080800`, final-test runner in `59f7a1d`). What precedes each run is its registration, not
  its code.

## 2026-10-19 — After the report: gap closure, packaging, clean-environment check, next experiment

The task file was checked line by line after the report. No new experiment was required, but the
write-up and the packaging had gaps. They were closed as follows.

- **REPORT additions:** architectural choices with reasons; leakage control; metric validity
  checks; dev category table; failed runs; the strongest alternative explanation; what the
  experiments can and cannot establish; hardware and runtime; the complete API call table; incomplete
  work; reused code.
- **This log** now holds the hypothesis cards, the predictions and a decision chronology (added by a
  parallel session, then checked).
- **Evidence snapshot** (user decision): 406 minimised records in `evaluation/evidence_snapshot/`.
  Scores recomputed from the snapshot are byte-identical to the committed ones.
- **Figures and results page:** nine deterministic figures (`scripts/make_figures.py`) and
  `results/index.html`.
- **New private repository** `aimultiple-rag-investigation`, holding the full history.

**Clean-environment check** (fresh clone, no data, no key):
- snapshot scoring byte-identical;
- the rebuilt corpus fingerprint, chunk hashes and embedding vectors equal the manifests;
- self-test 10/10;
- full-data scoring and the figures byte-identical;
- no API calls.

Timings are in REPORT §19.

**Next experiment** (input: GPT 6 report,
[docs/next-experiment-research-report-tr.md](docs/next-experiment-research-report-tr.md)):
- **Proposal:** an oracle-anchor diagnostic: E1 against E1 with the anchor replaced by the
  annotated target product, on 8 new product-disjoint questions, with 3 repeats.
- **Evaluation against our traces:** no conflict with earlier decisions.
- **Exploratory observation** (post-hoc, `scripts/oracle_anchor_precheck.py`, spent test traces
  only, no tuning):
  - In all 4 wrong-anchor cases the correct anchor would select exactly B's 5 nearest; the asked
    product had only 1–2 candidates.
  - Both E1 test losses are wrong-anchor cases.
  - So, where the count rule fails, a correct anchor mainly undoes E1's harm rather than adding
    evidence.
- **User decisions:** adopt GPT 6's design and add an offline T/C/B packet pre-check, with the
  readings of "T = B" and "T new" fixed in advance. Include the observation, labelled as
  exploratory.
- **Sources** (all four verified): AmbER (ACL 2021), Deceptive Grounding (arXiv 2026, preprint),
  Li & Ouyang (Findings of EMNLP 2025), LongTailQA (LREC 2026).

### Deeper analysis figures (packaging, after the test)

- **Input:** a gallery of 16 candidate charts and 4 visual fixes, all computed from saved runs.
- **User decisions:** add 8 charts (paired outcomes, dev → test, packet composition, anchor
  diagnostic, citation behaviour, answer status and length, tokens and latency, bootstrap). Do not
  adopt the title rewrites, the figure cuts or the page restructuring.
- **What the new views show** (descriptive, no new calls):
  - E2's packets are almost product-pure but carry about half the evidence of B's.
  - E1's anchor was another product only when the asked product had 1–2 of the 10 candidates.
  - Lower CC coincides with more answers that carry no inline label (E2 dev, E1 test).
  - Latency stays at 1–2 s across prompt sizes; E2's test prompts are about a third smaller.
- **Deviation from the metric spec, approved by the user as exploratory:** a question-level
  bootstrap of the paired test ΔA (10,000 resamples, seed 42). E1 − B −0.025, range
  [−0.10, +0.05]; E2 − B −0.075, [−0.225, +0.05]; B − NR +0.875, [+0.775, +0.95]. It changes no
  conclusion and is reported in REPORT §18 as resampling variability only.
- **README:** at the user's request, rewritten as a short walkthrough of the figures (system,
  retrieval vs no retrieval, the weakness, the two experiments, the test, the anchor failure,
  the exploratory bootstrap), with the remaining figures collapsed.

### Final pre-submission check

- **Secrets:** the real `.env` values were searched for in every blob of the git history (both
  repositories, all branches), in all commit messages and in the ZIP: no match, and no generic key
  pattern.
- **Against the task PDF:** no forbidden step (one test run, no tuning on test, free-tier
  generator). Two problems were found and fixed in the documents:
  - REPORT §9 and this log presented the H1, H3 and H4 challenge criteria as pre-registered. Only
    H2's falsifiers were registered; the others are now labelled as written after the test, and
    REPORT §21 says so.
  - The wall clock was understated (about 12 h); by the git timestamps it is about 13 h.
- **Numbers:** four statements did not match their sources and were corrected (NR abstentions
  15/20 vs FA-corpus 16/17, FA-corpus counts questions not facts, the E2 − B leave-one-out range
  lies below zero, the second review covers the required subset rather than every row).
- **ZIP:** now also carries `git-history.bundle`, so the commit order can be checked without access
  to the private repository (user decision).
