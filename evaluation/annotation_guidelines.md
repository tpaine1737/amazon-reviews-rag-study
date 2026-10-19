# Annotation Guidelines (eval-guidelines-v1)

Written before any evaluation question was drafted. Based on the Stage 5 research report
([docs/stage5-evaluation-dataset-research-report-tr.md](../docs/stage5-evaluation-dataset-research-report-tr.md))
and the user's decisions recorded in [docs/DECISIONS.md](../docs/DECISIONS.md).

## Roles and disclosure

- **Drafting (first pass): Claude (Claude Opus 5.5, AI assistant).** Selects candidates with the
  deterministic procedure below, reads the canonical records, writes questions, reference answers,
  atomic facts, evidence spans, sufficient sets, joint-necessity checks and scope audits.
  Recorded as `annotation.creation_method = "ai_draft_evidence_first"`.
- **Second pass: the user (human), blind.** Sees the question and every canonical source of the
  product, but not the draft gold, gives an independent judgement, then compares with the draft and
  accepts, revises or rejects. Recorded as `review_mode = "independent_human_blind_review"`.
  Any AI assistance the reviewer uses is disclosed in `annotation.review_assistance` and
  `review_attestation.json`; the review page export is kept verbatim in `blind_review_results.json`.
- No model output (retrieval results, RAG or no-retrieval answers) is used to select, write or keep
  any question. No LLM judge is used to verify gold.

## Corpus scope and knowledge boundary

Every question is about the frozen corpus `corpus-v1` (fingerprint `2a0795d2…`): the 25,000 sampled
reviews and the metadata of their products. "Insufficient" means *no verified support in this corpus
for this product*, never "unknown in the world". Gold spans point to the canonical **normalised**
field text (`normalized` view, Unicode code points, `[start, end)`); typed snapshot values
(`typed.price_usd_at_crawl`, `typed.average_rating`, `typed.rating_number`) are referenced by field
path with the value as quote. Images, videos and `user_id` are outside the boundary.

## Set design (fixed before drafting)

| Category | Dev | Test | Evidence requirement |
|---|---:|---:|---|
| `metadata_lookup` | 2 | 3 | at least one explicit metadata fact |
| `single_review_lookup` | 2 | 3 | one verified review observation |
| `review_plus_metadata` | 2 | 6 | a metadata fact **and** a review fact; neither source type alone suffices |
| `multi_review_synthesis` | 2 | 4 | at least two distinct reviews are required |
| `evidence_limits` | 2 | 4 | dev: 1 insufficient + 1 partial; test: 3 insufficient + 1 partial |
| **Total** | **10** | **20** | 24 answerable, 2 partial, 4 insufficient |

Category precedence: if a required part is unsupported → `evidence_limits`; else both source types
required → `review_plus_metadata`; else ≥2 reviews required → `multi_review_synthesis`; else one
review → `single_review_lookup`; else `metadata_lookup`. Secondary tags (`conflict`,
`variant_specific`, `numeric`, `negation`) are recorded where they occur naturally; they are not
manufactured. Cross-product comparisons are out of scope for v1.

## Split and candidates (before any question is written)

- Group = one `parent_asin` (no cross-product duplicate review texts exist in corpus-v1, so no
  alias edges are needed).
- Split: `sha256("stage5-product-split-v1\n42\n" + corpus_fingerprint + "\n" + parent_asin + "\n")`
  as an integer, mod 3: 0 → dev pool, 1 or 2 → test pool.
- Candidate order inside a split: ascending `sha256("stage5-candidate-order-v1\n42\n" +
  corpus_fingerprint + "\n" + parent_asin + "\n")`.
- Slots are filled in the fixed order C → F(insufficient, partial) → D → B → A, dev before test,
  with the first source-eligible group not already used. Source-only eligibility rules are in
  `rag_assessment/evalset.py`. One final question per group.
- If a reserved group cannot yield a good question (pre-screen or QA), the next eligible group in
  the same split's order replaces it; every decision and reason goes to `candidate_log.jsonl`.
  At most 6 extra fully drafted candidates; the split, seed and order are never changed.

## Writing a question (evidence first)

1. Read every canonical source of the product (metadata fields and all its reviews in the corpus).
2. Choose 1–3 atomic, source-supported facts; write them down with exact quotes.
3. Then write one natural English question that names the product recognisably (short product
   name, optionally a distinguishing detail) and asks for the facts. Do not put the answer, a long
   supporting sentence, a source ID or a row number into the question. Use the same natural scope
   wording for answerable and unanswerable questions (no "according to the selected records" only on
   negatives).
4. Write a short `expected_answer`. Review observations are attributed ("a reviewer reports…");
   listing facts are attributed to the listing; snapshot values are labelled as listing values.
5. Prefer questions with one natural answer; narrow the question instead of listing many branches.

## Facts, evidence and sufficiency

- One `required_fact` = one checkable proposition, with `acceptable_variants` for paraphrases and
  verified unit equivalents. Different observations are not variants.
- Every gold span: `evidence_id`, `source_id`, `source_type`, `field_path`, `start`, `end`, `quote`
  (must equal the span exactly), `supports_fact_ids`, `role` (`gold_support` | `supplementary` |
  `scope_context`), `relevance_grade` (0, 1, 2; unjudged sources are not 0).
- `required_evidence_sets`: list of alternatives (OR); each alternative is a list of evidence IDs
  that together support all supported facts (AND). Register alternatives when another source
  supports the same fact.
- The metadata title shown as an identity prefix is product identity, not a metadata fact that
  makes a question "joint".

## Joint necessity (`review_plus_metadata`)

Using every metadata field and every review of the product: record which required facts are
missing from a metadata-only view and from a review-only view (`metadata_only_missing_fact_ids`,
`review_only_missing_fact_ids`, short rationale). Both lists must be non-empty and the union must
cover all facts.

## Multi-review synthesis

At least two distinct canonical reviews must be required (two chunks of one review do not count).
Ask about what reviewers report on one aspect; never about prevalence ("most customers").

## Evidence limits (insufficient and partial)

For each such question a scope audit lists every source of the product, the fields read, the
search terms/aliases tried, near-miss evidence, and the result `no_verified_support` (or
`insufficient_evidence_strength`). Absence in retrieval output is never evidence of absence.
Partial questions also carry the supported facts and a sufficient set for the supported part, plus
`unresolved_requests`. Prefer narrow, ordinary product attributes over generic clinical or
current-price questions.

## Things never asserted in gold

Prevalence from a few reviews, clinical efficacy, causes of disagreements, attributes of other
variants, current prices or ratings, or the reviewer's identity.

## QA, acceptance and changes

- Automatic checks (`rag_assessment.evalset validate`): schema/enums, exact quote = span, sources
  exist and belong to the product, set references, answerability invariants, exact counts, one
  question per group, no duplicate questions.
- Human second pass (blind) on all 30; disagreements go back to the sources, not to the fluent
  draft. Outcomes: accept / revise (re-run affected checks) / reject (replace from the same split
  and category queue). A revision is transcribed as before/after evidence in
  `review_revisions.jsonl`; the ingest step applies it and re-runs every automatic check.
- Status `source_verified` only after both passes. Freeze v1 before any tuning; after freeze, every
  change is an append-only entry in `annotation_changes.jsonl` with the reason and whether model or
  test outputs had been seen.
