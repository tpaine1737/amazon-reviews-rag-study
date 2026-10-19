# Metric Specification (stage6-metric-spec-v1)

Binding definitions for every reported score. Source: the GPT 6 Stage 6–7 report
([docs/stage6-7-evaluation-baseline-research-report-tr.md](../docs/stage6-7-evaluation-baseline-research-report-tr.md)),
adopted as written by the user, with the project's earlier decisions kept (generator
`gemini-3.5-flash-lite` via `generateContent`, short source IDs, local token estimate).
Implementation: `src/rag_assessment/scoring.py` (`scorer-v1`). Semantic judgements follow
[judgment_rubric.md](judgment_rubric.md). Synthetic validity checks:
[metric_sanity_checks.json](metric_sanity_checks.json).

## Units and links

question → required facts / unresolved requests → gold evidence spans and sufficient sets →
ranked chunk groups (top-10 recorded, top-5 pre-packing) → exact delivered packet → selected
response → material claims and inline citations → saved judgements → question scores → aggregates.

- **Evidence unit**: `(source_id, field_path, [start, end))` in Unicode code points of the
  canonical normalised field, plus the exact quote. Chunk IDs and S-labels are never gold.
- **Chunk group**: one dense hit = its primary segment plus, for a review, the metadata title
  identity segment. Labels `S1…Sn` are packet-local.
- **Visibility** `z(e, X) = 1` iff the union of the canonical ranges of the same source and field
  shown in X fully contains the gold span (adjacent/overlapping ranges merge; a missing single code
  point gives 0; a span overlapping masked exposure text is not visible). A title identity
  prefix exposes only the title text actually shown. Each evidence ID earns credit at most once.

## Retrieval (RAG only)

`S_q` = registered `required_evidence_sets` (outer OR, inner AND). `L5` = the first five candidate
groups before packing. `P` = the packet actually delivered with a completed provider response.

| Metric | Definition |
|---|---|
| **H@5** (primary) — Registered All-Required-Evidence Hit | `max over S in S_q of prod over e in S of z(e, L5)` |
| C@5 — Best-Set Evidence Coverage | `max over S in S_q of (sum over e in S of z(e, L5)) / |S|` |
| D — Delivered Evidence Hit | as H with `P`; only when the packet is linked to a completed attempt (request/packet hashes), else null with `not_submitted` / `delivery_unconfirmed` |

N/A: insufficient questions (`S_q = []`), every NR row, missing/blocked retrieval (reason-coded, not
0). Partial questions are scored on their known part. Invariants: `D ≤ H`; `H = 1 ⇔ C = 1`.
`[[]]`, unknown evidence IDs or field-hash mismatches stop scoring (annotation gate).
Planned eligible: dev 9, test 17. H = 0 means "no registered set fully retrieved", not "context
insufficient".

## Answer quality (RAG and NR, same rubric)

Inputs per answer: `c_j ∈ {0,1}` for each known required fact (m facts), `b_l ∈ {0,1}` for each
unresolved request (u requests), `E` (≥1 material error: contradicted fact, wrong product/variant,
negation, scope error, review report presented as product/manufacturer fact), `U` (≥1 material
extra claim that cannot be checked within the frozen sources). `C = Σc/m` (N/A if m = 0),
`B = Σb/u` (1 if u = 0, arithmetic only).

- m > 0: `A_sem = 1` if `C = 1, B = 1, E = 0, U = 0`; `0.5` if `C > 0` otherwise; `0` if `C = 0`.
- m = 0 (insufficient): `A_sem = 1` if `B = 1, E = 0, U = 0`; `0.5` if `B > 0` otherwise; `0` if `B = 0`.
- **A (primary, delivery-aware)** = `A_sem` for a usable response with completed judgements; `0`
  for a closed provider failure, timeout, contract-unusable output or planned-but-not-run row (the
  reason is kept; `A_sem` is N/A). Pending judgements make A pending, never 0 or 1.

Usable response = one JSON object with exactly `answer`, `answer_status` (enum), `citations`
(string array), `limitation`. Word limit, citation-array mismatch, invalid labels, NR citations
and status/text mismatch are soft flags and do not change `A_sem`.

## Grounding (RAG only)

`F_out` = material atomic claims in `answer` + `limitation` (duplicates merged).
**G (primary)** = `Σ g(a, P) / |F_out|`, `g = 1` iff the delivered packet (possibly several
sources together) supports the claim with the right identity and every qualifier.

Citation diagnostics (RAG only): **V** = valid labels / all produced labels (label valid iff it
resolves to a visible span in this packet; N/A if no labels); **CC** = claims with ≥1 inclusion-
minimal sufficient set of their own valid citations / claims; **CP** = (claim, label) pairs whose
label is valid and belongs to one of the claim's minimal sets / all such pairs (N/A if none).
`null` = pending, `[]` = judged unsupported. N/A for NR, zero-claim answers and unusable output.

## Abstention behaviour (no combined primary)

Denominators: usable, semantically judged eligible answers; always shown with
`n_scored / n_planned_eligible`.

| Metric | Event | Eligible | Planned dev / test |
|---|---|---|---|
| CAR — Correct Abstention Rate | every unresolved request correctly bounded and `E = U = 0` | insufficient questions | 1 / 3 |
| FA-corpus | ≥1 known required fact explicitly withheld for lack of information | m > 0 | 9 / 17 |
| UAR — Unresolved-Target Assertion | ≥1 unresolved target asserted anyway | u > 0 | 2 / 4 |
| FA-context (RAG diagnostic) | as FA-corpus | m > 0 and packet sufficiency `yes_registered_set` / `yes_alternative_adjudicated` | from packets |

Behaviour is read from the text, not from the model's `answer_status`.

## Aggregation and uncertainty

- One selected response and one score row per planned question × condition; retries are not
  extra samples.
- **Question-macro** means for H/C/D/A/G with `n_scored / n_eligible` in every cell; all five
  categories reported; category-macro only if all five category means are defined.
- If A judgements are pending for r of N rows with known sum T, only the arithmetic bound
  `[T/N, (T+r)/N]` may be shown (not a confidence interval).
- Status counts per condition: planned / attempted / provider_completed / contract_usable /
  semantically_scored / failed / not_run.
- **Paired RAG − NR**: `d_q = A_RAG − A_NR`; mean delta, raw win/tie/loss and every regression ID;
  the complete-pair subset shown separately.
- **No p-values or confidence intervals.** Uncertainty view = raw counts, paired deltas, category
  breakdown, concrete cases and the **leave-one-product-group-out range**
  `[min_j Δ_{-j}, max_j Δ_{-j}]`, `Δ_{-j} = (Σd − d_j)/(N − 1)` (each question is its own group).
- Rates shown to at most one decimal of a percent, normalised scores to two decimals; exact
  numerators/denominators stay in the files.

## Fixed baseline conditions

Same generator for RAG and NR (`gemini-3.5-flash-lite`, `generateContent`, `thinking_level=LOW`,
2,048 output tokens, no sampling parameters, 90 s timeout, one transient retry per row from a
global reserve of 20, no quality retries). Retrieval k = 5 with 10 recorded candidates; the
optional pre-baseline k tuning of the Stage 3–4 report is not used. Dev calls run in question pairs,
five RAG→NR and five NR→RAG, ordered by SHA-256 of
`["stage7-dev-pair-order-v1", 42, evaluation_manifest_sha256, question_id]` within each category and
`["stage7-dev-question-order-v1", …]` globally.

## Versioning

`stage6-metric-spec-v1` (this file), `judgment-rubric-v1`, `scorer-v1`. Bug fixes, rubric changes
and gold amendments are separate change types; any change after scores exist keeps the old
version and rescores every condition with the new one.
