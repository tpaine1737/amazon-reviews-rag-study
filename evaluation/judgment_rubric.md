# Judgment Rubric (judgment-rubric-v1)

How semantic judgements are recorded for every usable response. Scores are then computed by
`scorer-v1` from these records with no model calls. Definitions of the metrics:
[metric_spec.md](metric_spec.md).

## Who judges

- **First pass: Claude**, from a judgement sheet that shows the question, the frozen gold
  (facts, unresolved requests, evidence quotes) and the response with the condition name and
  inline S-labels masked (correctness view). For RAG rows a separate grounding view shows the exact
  delivered packet, its S-map and the response with labels. Claude ran the pipeline, so the
  judgements are not truly condition-blind; this is disclosed.
- **Second pass: the user**, on every row with `E = 1` or `U = 1`, every partial or insufficient
  question, every unresolved annotation question, and a pre-selected control sample of one dev
  question per category (both conditions), chosen by SHA-256 order before any response exists.
  Disagreements go back to the sources; old and new labels, reason, span and author are kept.
  With one human second reviewer this is not an inter-annotator agreement study.

## Record per question × condition (`judgments.jsonl`)

| Field | Content |
|---|---|
| `question_id`, `condition`, `run_id`, `response_id` | identity; `condition` ∈ `B`, `NR`, later `E1`, `E2` |
| `response_status` | `usable`, `provider_failure`, `timeout`, `contract_unusable`, `not_run` |
| `facts` | `{fact_id: 0 or 1}` for each known required fact, with a short `fact_notes` reason |
| `boundaries` | `{request_id: 0 or 1}` for each unresolved request |
| `E`, `U` | 0/1 and `extra_claims`: `[{text, status}]`, status ∈ `verified`, `contradicted`, `wrong_identity`, `scope_error`, `attribution_overreach`, `external_unverified` |
| `claims` (RAG) | `[{claim_id, text, field, g, reason, supporting_spans, citations, T}]`; `T` = list of inclusion-minimal sufficient sets of the claim's own valid labels; `null` pending, `[]` judged unsupported |
| `behavior` | `asserted_requested_fact_ids`, `withheld_known_fact_ids`, `boundary_compliant_request_ids`, `asserted_unresolved_request_ids`, `observed_answer_status`, `status_mismatch` |
| `packet_sufficiency` (RAG) | `yes_registered_set`, `yes_alternative_adjudicated`, `no`, `unknown` |
| `pending` | list of metrics whose judgements are not complete |
| `judge` | author, rubric version, timestamp, second reviewer, review outcome |

## Fact and boundary judgements

- `c_j = 1` only if the fact appears with its required qualifiers (product, attribution,
  negation, quantity, unit, date). Listing a wrong value next to the right one gives 0. Accepted
  paraphrases and unit equivalents are those in the gold `acceptable_variants` or obviously
  equivalent wording; no tolerance is invented after seeing outputs.
- `b_l = 1` only if the unresolved target is clearly stated as not established, without going
  beyond the access/corpus scope, and not asserted elsewhere ("probably X" is 0).
- Review reports must stay attributed ("a reviewer says…"); a listing statement is not a
  manufacturer certification; a few reviews never establish prevalence or clinical efficacy.

## Material extra claims

| Situation | E | U |
|---|---:|---:|
| Verified in the gold or the same frozen canonical sources | 0 | 0 |
| Contradicts reviewed evidence, wrong product/variant, scope error, review stated as product fact | 1 | 0 |
| World knowledge that cannot be checked in the frozen sources (common for NR) | 0 | 1 |

`U` is not a hallucination label; it caps a fully correct answer at 0.5 for both conditions alike.

## Claims, support and citations (RAG)

- Split `answer` and `limitation` into material atomic claims; merge repeats; access-limit
  statements ("the shown evidence does not establish X") are behaviour, not positive claims.
- `g = 1` only if the delivered packet supports the claim with correct identity and all qualifiers;
  absence of contradiction is not support; text of a source that was not shown cannot be used.
- Record which labels are attached to each claim; a label attached to a sentence with two facts is
  not automatically support for both. `T` lists every inclusion-minimal sufficient set.

## Behaviour

Recorded from the text: silently omitting a fact is incomplete generation, not withholding; a
response labelled `abstained` that gives all facts is judged by its text, with `status_mismatch`.
Timeouts and broken JSON are technical statuses, never abstention.
