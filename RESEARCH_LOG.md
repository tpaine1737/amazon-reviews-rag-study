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

**Literature linked to the weakness:** Conti et al. (EMNLP 2025), Chen et al. (EMNLP 2024), Yun &
Kim (arXiv 2026), Xiong et al. (2021), Joren et al. (ICLR 2025), Hagström et al. (ACL 2025), Wallat
et al. (ICTIR 2025) and Liu et al. (TACL 2024). The citations are taken from the Stage 8 report and
will be checked against the sources before the final report.

**Waiting on:** commit of the pre-registration, then the E1 implementation and run (10 calls).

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
  leave-one-out [−0.05, 0.00]. ΔH@5 +1/17 (q-b1fa0d3b), ΔG +0.03.
- **E2 − B: −0.075.** 1 win, 16 ties, 3 losses (q-02782835, q-23206fb3, q-36a66ed7).
- **B − NR: +0.875.** 20 wins.

**Reading:** on unseen questions the selected approach raised evidence coverage (H@5, D) and
grounding (G) but not answer quality; A is −0.025, a single-question-sized difference.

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

