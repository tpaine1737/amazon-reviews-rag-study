# Report — A dense RAG pipeline over Amazon Health & Personal Care reviews: baseline, a product-identity weakness, two experiments and a held-out test

All numbers below are recomputed from saved outputs with no new model calls (see
[Reproducing the numbers](#16-reproducing-the-numbers)). The chronology of every decision is in
[RESEARCH_LOG.md](RESEARCH_LOG.md), and the decision records are in
[docs/DECISIONS.md](docs/DECISIONS.md).

## 1. Summary

- **The baseline works, and retrieval is what makes it work.** On the 20 held-out test questions,
  dense RAG scores **A = 0.875** (answer score: 0 / 0.5 / 1 per question). The same generator with
  no retrieval scores **0.00**: it abstains on 16 of 17 answerable questions and asserts an
  unsupported answer on all 4 partial or insufficient targets. The paired difference RAG − NR is
  **+0.875**, with RAG ahead on 20 of 20 questions.
- **Observed weakness: product identity is lost across the pipeline.** On dev, every answer point
  RAG lost (1.5 of 10) came from evidence that was not tied to the asked product:
  - a listing chunk embedded without the product title was never retrieved;
  - near-identical products crowded the asked product's review out of the top 5;
  - reviews of other products in the packet were attributed to the asked product.
- **Hypothesis H2 (product-incoherent top-5 selection) was pre-registered and tested.**
  - Experiment 1 used a gold-free product-coherent selector. On dev it moved A from 0.85 to 0.90,
    H@5 from 0.78 to 0.89 and wrong-identity answers from 2 to 0.
  - A new error in a fresh sample tripped a registered regression trigger, so the branch was
    recorded as *degrades / mixed gain*.
  - Experiment 2 removed only the distractors. Every one of its pre-registered predictions held:
    the identity gain comes from removing other-product evidence, and the coverage gain needs the
    anchor product's lower-ranked evidence.
- **On the held-out test, the selected approach (E1) did not improve answer quality.**
  - A fell from 0.875 to 0.85 (1 win, 17 ties, 2 losses), a single-question-sized difference.
  - Evidence coverage rose: H@5 from 0.82 to 0.88. Grounding rose: G from 0.91 to 0.97.
    Wrong-identity answers fell from 2 to 1.
  - The rule chose the wrong anchor product in 3 of 20 test questions. That is the method's main
    weakness.
  - One E1 "loss" was a correct refusal to use another product's review. B scored higher on that
    question only because the misattributed review happened to say what the unseen correct review
    says. The answer metric rewarded the lucky error, and this report keeps the score as measured.

## 2. Task, constraints and how the work was done

The task was to build a RAG system over at least 25,000 reviews with matching metadata, using free
local embedding and vector-store components and a free-tier generator. Then: build an evaluation
set of at least 30 questions (at least 10 dev and 20 test before any tuning), compare RAG with no
retrieval on at least three quality dimensions, find a weakness, write at least four hypotheses
before intervening, run two linked experiments, test once on held-out data, and report.

**Time.** The assessment budget is 8 hours. The repository was initialised at 08:19 (+03:00), and
the final test finished at about 20:10, roughly 12 hours of wall clock. No separate effort ledger
was kept, so the 8-hour budget is **not claimed to be met**.

**AI assistance.** The work was AI-assisted throughout:
- Claude: code, analyses, first-pass judgements, documents.
- GPT 6: one research report per stage, with the user making every decision.
- Codex: an aid in the user's reviews.

The details are in [section 18](#18-ai-assistance-disclosure).

## 3. Data and corpus (corpus-v1)

- **Source:** Amazon Reviews 2023, *Health_and_Personal_Care* (McAuley Lab). The raw review and
  metadata files are hashed in [manifests/raw_sources.json](manifests/raw_sources.json).
- **Sample:** a review-level SHA-256 hash sample (seed 42) of 25,000 reviews, plus a 5,000-review
  reserve, after exact-byte deduplication (5,130 duplicates).
  - The sample covers 11,794 products, with 100% metadata match on `parent_asin`.
  - IDs are short: `r000050` for reviews, `m-<parent_asin>` for metadata.
  - Text views: `norm-v1` (normalisation) and `exposure-v1` (masks URLs, emails and phone numbers).
  - Corpus fingerprint: `2a0795d2…`. Policy: [docs/data_policy.md](docs/data_policy.md).
- **Licence:** the dataset has no explicit redistribution licence. Raw files, the corpus and the
  index are therefore not committed; they are rebuilt from checksum-verified sources. Saved run
  outputs contain only the evidence passages that were shown to the model.

## 4. System

| Stage | Baseline B |
|---|---|
| Documents | Separate review and metadata documents. Review embedding text = the product title as an identity prefix (≤ 64 BGE tokens) + the review. Metadata = labelled lines (title, features, description, details, listing snapshot). 36,794 documents → 39,585 chunks of ≤ 320 BGE tokens (40-token overlap only inside long texts). |
| Embedding | `BAAI/bge-base-en-v1.5` at a pinned revision; CLS pooling, normalised fp32, query instruction. |
| Index / search | LanceDB 0.40.0, exact cosine (no ANN); 10 candidates recorded. |
| Selection and packing | The 5 nearest chunks, packed as whole groups with response-local labels S1…Sn. A review's product title is shown as a separate "title only" metadata segment. Evidence budget 3,000 tokens; input budget 4,096 (`pack-v1.1`). |
| Generator | `gemini-3.5-flash-lite` (Gemini API free tier, `generateContent`), thinking LOW, 2,048 output tokens, no sampling parameters, JSON output `{answer, answer_status, citations, limitation}`. Prompts RAG-P1 and NR-P1. A validator flags contract problems and never repairs them. First completed response only, at most one transient retry, exact-match cache. |
| No-retrieval baseline NR | Same generator and decoding, NR-P1 prompt, no evidence. |

Settings: [configs/baseline.toml](configs/baseline.toml). The experiment variants differ only in
`retrieval.selection` ([configs/e1_product_coherent.toml](configs/e1_product_coherent.toml),
[configs/e2_distractor_removal.toml](configs/e2_distractor_removal.toml)).

## 5. Evaluation set (eval-v1)

- **Design:** 30 questions, 10 dev and 20 test, split by product-group SHA-256 with one question per
  product.
  - Categories: metadata lookup 5, single-review lookup 5, review + metadata 8, multi-review
    synthesis 6, evidence limits 6.
  - Answerability: 24 answerable, 2 partial, 4 insufficient.
- **Annotation:**
  - Claude drafted each question evidence-first from the canonical records of one product, with
    atomic required facts and exact evidence spans in normalised coordinates.
  - Evidence is stored as OR-of-AND sufficient sets, with joint-necessity checks and scope audits.
  - Machine checks run on spans, sets, counts and invariants.
  - Rules: [evaluation/annotation_guidelines.md](evaluation/annotation_guidelines.md).
- **Second pass:** a blind review by the user: their own answerability and answer first, then the
  draft revealed. The user reported using Codex as an assistant at one point; this is recorded.
  - Blind answerability agreement was 30/30.
  - 29 questions were accepted. One evidence span was extended so it supports the whole fact.
  - Frozen as eval-v1 ([evaluation/evaluation_manifest.json](evaluation/evaluation_manifest.json))
    before any model run.

## 6. Metrics

The specification is [evaluation/metric_spec.md](evaluation/metric_spec.md) and the rubric is
[evaluation/judgment_rubric.md](evaluation/judgment_rubric.md). Scores are computed by `scorer-v1`
from saved judgements.

- **Retrieval:**
  - **H@5:** at least one registered sufficient set is fully visible in the condition's selected
    5 groups.
  - **C:** best partial coverage.
  - **D:** the same test on the packet that was actually delivered.
- **Answer A (0 / 0.5 / 1):**
  - 1 = every required fact is present with its qualifiers, every unresolved target is bounded, and
    there is no material error (E) or unverifiable extra claim (U).
  - 0.5 = partial.
  - 0 = no fact.
- **Grounding:**
  - **G:** the share of material claims supported by the delivered packet, with the right product
    and all qualifiers.
  - Citation diagnostics: **V** (label validity), **CC** (claims carrying a sufficient set of their
    own inline labels) and **CP** (citation precision).
- **Behaviour:**
  - CAR: correct abstention on insufficient questions.
  - FA-corpus: a known fact explicitly withheld.
  - UAR: an unresolved target asserted anyway.
- **Aggregation and uncertainty:** question-macro means; paired differences with win/tie/loss and
  the leave-one-out range. No p-values or confidence intervals on a 10/20 purposive set.
- **Who judged:**
  - Claude did the first pass, from a condition-masked correctness view and a separate packet view.
    Because Claude ran the pipeline, the judgements are not truly blind.
  - The user did a mandatory second review of every row with E or U = 1, every partial or
    insufficient question, a control sample of one question per category, and every variant row
    that differs from B.
  - Disagreements were resolved against the sources. Old and new labels are kept in
    `judge.resolution`.

## 7. Development baseline (10 dev questions)

| | B (RAG) | NR |
|---|---|---|
| A | **0.85** | 0.15 |
| H@5 / D | 0.78 / 0.78 (7/9) | n/a |
| G | 0.93 | n/a |
| V / CC / CP | 1.00 / 0.81 / 0.92 | n/a |
| CAR · FA-corpus · UAR | 1/1 · 2/9 · 0/2 | 1/1 · 8/9 · 1/2 |

Paired A (RAG − NR): +0.70, 9 wins / 1 tie / 0 losses.

The user's second review covered 14 of 20 rows: 12 agreed and 2 were corrected, neither changing A.

## 8. Observed weakness: product identity is lost across the pipeline

The diagnosis was read only from recorded traces, with no new retrieval or model calls. The
1.5 A points RAG loses on dev all come from three questions:

| Dev question | First stage where the asked product's evidence is lost |
|---|---|
| q-719acc65 (review + metadata) | **Representation.** The required listing field is in metadata chunk `c01`, whose encoder text has no product title. It is not among the 10 candidates. 2,524 of the 14,316 metadata chunks have no title. |
| q-74fe36fc (multi-review) | **Selection.** The gold review is at rank 8, behind two reviews of a different Hitachi Hada Crie model. **Generation:** one of those is attributed to the asked product. |
| q-966ed90a (multi-review) | **Generation.** The packet holds the full registered set, yet a review of another konjac sponge set (rank 5) is attributed to the asked product. |

Counterexamples:
- All 10 packets contain other products' sources, and 8 answers keep products apart.
- 7 of 9 positive-gold questions have H@5 = 1.
- No dev question loses evidence in packing (H = D everywhere).
- No dev question has a sufficient packet and still misses a fact.

The Stage 8 research report had proposed four candidates conditional on a hypothetical symptom.
The traces rule out its selection rule anchored on the rank-1 review (that review was the wrong
product in q-74fe), its packing-loss class and its sufficient-context class. They confirm its
title-less metadata class.

**Validity note.** The q-74fe question names "the Hitachi HADA CRIE facial moisturizer massager",
which also fits a second model. Its labels were kept, because the answer mixes two models'
reviews without telling them apart, and the ambiguity is recorded as a limitation.

## 9. Four hypotheses and the choice

| | Mechanism | Minimal test | Primary endpoint | Status |
|---|---|---|---|---|
| **H1 — representation** | Title-less metadata continuation chunks are not reachable by product-specific queries. | Add the title to the embedding view of the 2,524 chunks; display unchanged. | ΔH@5 | Deferred: one dev case, and E1 cannot reach it. |
| **H2 — selection** | Distance-only top-5 selection is product-incoherent: near-identical products displace the asked product's evidence and enter the packet as distractors. | Gold-free product-coherent selector over the same 10 candidates. | ΔH@5 and the number of wrong-identity answers | **Selected** |
| **H3 — presentation** | A review's product is shown only as a `parent_asin` plus a separate title block. | Product title inline in each review header. | Wrong-identity claims | Deferred: generation side only. |
| **H4 — instruction** | The prompt never asks the model to check that a source is about the asked product. | One prompt sentence. | Wrong-identity claims | Deferred: generation side only. |

Selection used the Stage 8 rubric (evidence, testability, rival control, feasibility and
relevance, weighted 30/25/20/15/10). Claude's scores were H2 71, H4 69, H1 64 and H3 63, and the
user chose H2. It is the only hypothesis whose traces cover both retrieval and generation, and it
needs no re-embedding.

Each card's predictions, falsifiers, rivals and confounders, the regression triggers and the
baseline hashes were committed **before any intervention code existed** (commit `73b264c`):
[analysis/stage8_hypotheses_e1_preregistration.md](analysis/stage8_hypotheses_e1_preregistration.md).

## 10. Experiment 1 — product-coherent selection (dev)

**Rule (`select-v2-product-coherent`):**
1. The anchor product is the `parent_asin` with the most of the 10 candidates; ties go to the best
   rank.
2. Its chunks fill the 5 slots first; any remaining slots take the other candidates in rank order.
3. The original rank order is kept.

Nothing else changes. The B packets reproduce byte for byte under the new code. Seven packets were
identical to B and were answered from the exact-match cache. Three were new requests, one of which
needed a single transient retry after a 503.

| | B | E1 |
|---|---|---|
| H@5 / D | 0.78 / 0.78 | **0.89 / 0.89** (+1/9: q-74fe36fc) |
| A | 0.85 | **0.90** (+0.05; 1 win / 9 ties / 0 losses; leave-one-out [0.00, 0.06]) |
| G | 0.93 | 0.98 |
| Wrong-identity answers | 2 | **0** |

What happened against the predictions:
- **q-74fe36fc:** the gold review entered the packet, the other model's reviews left, and both facts
  were answered. As predicted.
- **q-966ed90a:** the distractor left and the misattribution disappeared, as predicted. However, the
  new sample dropped the "first time" qualifier of a 3-minute soak. The user's second review scored
  this as a scope error, so A stayed at 0.5.
- **q-719acc65:** unchanged, as predicted. That failure is H1's.
- **Not predicted:** the anchor was wrong in q-a2096f94, though without harm, because the asked
  product's review entered through a fill slot.

**Branch.** The registered trigger "new material E/U on a paired question" fires when read
literally, because of the new scope error. The branch is therefore `degrades /
mixed_gain_with_regression`. This label came from the second review, after E2 had already been
registered; the order of events is kept in the log.

## 11. Experiment 2 — distractor removal (dev)

**Rival tested.** Does the identity gain come from removing other-product distractors, rather
than from adding the anchor's lower-ranked evidence?

**Rule (`select-v3-distractor-removal`, registered after E1 and before any E2 code):** start from
B's 5 nearest, drop the chunks of non-anchor products and do not backfill. If none of the 5 belongs
to the anchor, the rule does not apply. The user kept this registered E2 after E1's branch label
changed.

| | B | E1 | E2 |
|---|---|---|---|
| A | 0.85 | 0.90 | 0.90 |
| H@5 / D | 0.78 | 0.89 | 0.78 |
| G | 0.93 | 0.98 | 1.00 |
| CC | 0.81 | 0.87 | 0.67 |
| Wrong-identity answers | 2 | 0 | 0 |

**Every registered prediction held:**
- Both misattributions vanished with no evidence added.
- q-74fe36fc stayed at A = 0.5 (H@5 = 0, F2 missing).
- q-966ed90a reached A = 1.
- The other questions were unchanged, with no new E or U.

**Reading.** On dev, the identity gain is explained by distractor removal, while the coverage gain
needs the anchor's added evidence; E1 does both. Not predicted: three E2 answers dropped their
bracketed inline labels (CC 0.67). Also, the E2 sample of q-966ed90a kept the qualifier that E1's
sample had dropped. That is consistent with E1's scope error being sampling variation (a post-hoc
reading).

## 12. Final test (20 held-out questions, run once)

**Approach fixed before the test.**
- E1 is the selected approach. E2 enters as an applicable variant. B and NR are the baselines.
- The protocol was committed before any test retrieval or output, including the second-review
  control sample, which was chosen from question IDs only:
  [analysis/final_test_protocol.md](analysis/final_test_protocol.md).

**Run `final-test-20261019T165118Z`:**
- 80 of 80 requests completed, with no retries. 12 E1 packets were identical to B and reused from
  cache.
- 68 rows got a first pass by Claude. The user second-reviewed 50: 41 agreed, and 9 were corrected
  to the reviewer's labels.
- Among the corrections, Claude's first pass had credited three facts on their "core proposition".
  That leniency was withdrawn, because the rubric forbids tolerance invented after seeing outputs.

| | B | NR | **E1 (selected)** | E2 |
|---|---|---|---|---|
| **A** | **0.875** | 0.00 | 0.85 | 0.80 |
| H@5 | 0.82 (14/17) | n/a | **0.88 (15/17)** | 0.76 (13/17) |
| D | 0.82 | n/a | 0.88 | 0.76 |
| **G** | 0.91 | n/a | **0.97** | 0.95 |
| V / CC / CP | 1.00 / 0.85 / 0.97 | n/a | 1.00 / 0.76 / 1.00 | 1.00 / 0.86 / 0.89 |
| Wrong-identity answers | 2 | 0 | 1 | 1 |
| CAR | 3/3 | 0/3 | 2/3 | 3/3 |
| FA-corpus | 0/17 | 16/17 | 1/17 | 1/17 |
| UAR | 0/4 | 4/4 | 0/4 | 0/4 |
| Anchor wrong | n/a | n/a | 3/20 | 3/20 |

**Paired A:**

| Comparison | Mean Δ | Win / tie / loss | Questions that changed | Leave-one-out |
|---|---|---|---|---|
| **E1 − B** | **−0.025** | 1 / 17 / 2 | + q-b1fa0d3b · − q-36a66ed7, q-4ee1240d | [−0.05, 0.00] |
| E2 − B | −0.075 | 1 / 16 / 3 | + q-1452a40c · − q-02782835, q-23206fb3, q-36a66ed7 | [−0.11, −0.03] |
| B − NR | +0.875 | 20 / 0 / 0 | all | [0.87, 0.89] |
| E1 − NR | +0.85 | 19 / 1 / 0 | | [0.84, 0.89] |

**Category A (B / E1 / E2):**

| Category | B | E1 | E2 |
|---|---|---|---|
| Metadata lookup | 1.00 | 1.00 | 1.00 |
| Single review | 0.83 | 0.67 | 0.33 |
| Review + metadata | 0.92 | 0.92 | 0.92 |
| Multi-review | 0.63 | 0.75 | 0.63 |
| Evidence limits | 1.00 | 0.88 | 1.00 |

**Reading.**
- The mechanism signature repeats on unseen data. Coverage rises (+1/17, q-b1fa0d3b), grounding
  rises (+0.06) and wrong-identity answers fall (2 → 1).
- The answer-level gain does not repeat. E1 ties B on 17 questions, gains on 1 and loses on 2.
- A difference of −0.025 equals one half-point on one question. The leave-one-out range spans
  zero, so the test supports neither an improvement nor a reliable degradation in A.
- E2 is clearly worse. With no backfill, a wrong anchor removes all of the asked product's
  evidence.

## 13. Three cases

**Case 1 — q-b1fa0d3b (test, multi-review): the intended mechanism.**
- *"What do reviewers say about how the More of Me to Love spring button pant extenders stretch?"*
- B's packet held one review of the asked product and one of another product. B's answer added that
  other product's complaint ("the spring is too soft for a big boy") as if it were about the asked
  product (wrong identity) and missed the second required review.
- E1's anchor (the asked product, which has the most candidates) replaced that review with the asked
  product's second review from rank 6–10. The answer gives both facts: a nice stretch that closes
  snugly, and plenty of room that stretches out if pulled too much.
- A went 0.5 → 1, H@5 0 → 1, G 0.5 → 1. E2 removed the distractor but added nothing, so it stayed
  at 0.5 without the misattribution.

**Case 2 — q-36a66ed7 (test, single review): identity behaviour versus the answer metric.**
- *"How does a reviewer say the TOULIFLY heated eyelash curler compares with traditional eyelash
  curlers?"* The asked product's only review was not retrieved by any condition.
- **B** attributed another curler's review ("much better than the regular eyelash curler, which I've
  never been good with") to TOULIFLY. The comparison happens to match the unseen TOULIFLY review,
  so the second review gave F1 = 1 with E = 1: A = 0.5, G = 0.
- **E1** anchored on a wrong product, but its answer declined: *"The supplied evidence does not
  contain a review for the TOULIFLY heated eyelash curler."* A = 0.
- **E2**, whose packet held only that wrong product, attributed it and stated that the review
  "mentions TOULIFLY", which it does not. A = 0.
- **Lesson:** a corpus-truth answer metric can reward a lucky misattribution over a correct refusal.
  The score is reported as measured and not re-labelled after the fact. The case also argues for
  reporting identity errors separately from A.

**Case 3 — q-02782835 (test, single review): the anchor rule's failure mode.**
- *"What caution does a reviewer give about taking down the Finypa mermaid latex balloon set?"*
- Another balloon set had more chunks among the 10 candidates, so it became the anchor.
- E1 still answered correctly (A = 1), because the gold review was rank 1 and entered through a fill
  slot.
- E2 dropped every non-anchor chunk, removing the gold review. It abstained ("the supplied evidence
  does not mention any caution…"), so A = 0 and H@5 = 0.
- The same failure on a question whose gold sits outside the anchor's chunks would hurt E1 too.
  Counting chunks is a weak signal of which product a question is about.

## 14. Failures, regressions and what did not work

- **E1's answer-level gain on dev (+0.05) did not replicate on test (−0.025).** The dev gain came
  from one question.
- **The anchor heuristic** was wrong in 1 of 10 dev and 3 of 20 test questions. It also assumes
  single-product questions. A comparison question would be harmed by design.
- **E2 regressions on test:** q-02782835 (gold removed by a wrong anchor), q-23206fb3 (a new
  attribution overreach in a fresh sample) and q-36a66ed7 (misattribution plus an invented claim).
- **New errors in fresh samples:**
  - dev: q-966ed90a E1 scope error;
  - test: q-23206fb3 E2 attribution overreach; q-4ee1240d E1 limitation text claiming that other
    products' reviews belonged to the asked product.
  - With one sample per condition, some of the measured differences are sampling variation.
- **Citation format:** CC fell in E1 (test 0.76) and in E2 (dev 0.67), because some answers carry
  no bracketed inline labels.
- **Not addressed:** H1 (title-less metadata chunks). The q-719acc65 failure remains, and so does a
  test question whose gold review no condition retrieved (q-36a66ed7).
- **Technical:** one transient 503 (E1 dev), retried once. Before the dev baseline, the runner had
  no request pacing for the 15-RPM free tier; pacing was added without changing any request.

## 15. Uncertainty and validity threats

- **Small, purposive sets:** 10 dev and 20 test questions. No inferential statistics. Each question
  is its own leave-one-out group.
- **One sample per condition.** Unchanged packets reuse the identical response, which removes
  sampling noise from ties but not from changed rows.
- **Judgements:**
  - The first pass is Claude's, and Claude ran the pipeline, so it is not truly blind.
  - The second pass is one human reviewer, who reported working partly in the Codex browser. This
    is not an inter-annotator agreement study.
  - Second-review corrections went in both directions (stricter and more lenient) and were applied
    symmetrically to copied rows.
- **The gold** was AI-drafted with a human blind second pass. Five dev/test products were partly
  unblinded in chat before review (recorded). One dev question is ambiguous about the product
  model (q-74fe36fc).
- **Metric artifact:** A scores corpus truth, so an answer that is right for the wrong reason can
  outscore a correct abstention (case 2). G and the wrong-identity counts should be read alongside A.
- **Time and assistance:** about 12 h of wall clock with AI assistance throughout. The 8-hour budget
  is not met.

## 16. Reproducing the numbers

No new generation call is needed. Scores are recomputed from the saved run records and judgements:

```bash
uv sync --locked
uv run python scripts/download_data.py                # raw files, SHA-256 checked against manifests/raw_sources.json
uv run python -m rag_assessment.corpus                # deterministic rebuild of corpus-v1 (fingerprint must match)
uv run python -m rag_assessment.documents             # chunks.jsonl, used to map gold spans to what was shown (no embedding needed)
uv run python scripts/run_sanity_checks.py            # metric validity suite (31/31) and adapters (8/8)
uv run python -m rag_assessment.baseline score        # dev B / NR  -> analysis/development_summary.json
uv run python -m rag_assessment.experiments score E1  # -> runs/e1_product_coherent_dev/comparison_with_B.json
uv run python -m rag_assessment.experiments score E2  # -> runs/e2_distractor_removal_dev/comparison_with_B.json
uv run python -m rag_assessment.final_test score      # -> runs/final_test/final_test_summary.json
```

**Saved records per run:** retrieval traces (10 candidates and the selection, with the anchor and
the original and selected ranks), exact packets, responses with every attempt, run manifests with
config and code hashes, judgements with resolutions, and the second-review exports. Every API call
is in [runs/api_ledger.jsonl](runs/api_ledger.jsonl): 111 requests in total.

| Purpose | Requests |
|---|---|
| Technical check | 6 |
| Token calibration (countTokens) | 4 |
| Dev baseline | 20 |
| E1 | 4 (including one 503 and its retry) |
| E2 | 9 |
| Final test | 68 |

No judge model was called through the API.

## 17. Primary sources linked to the weakness and the hypotheses

- Conti, Faysse, Viaud, Bosselut, Hudelot, Colombo. *Context is Gold to find the Gold Passage:
  Evaluating and Training Contextual Document Embeddings.* EMNLP 2025, pp. 22594–22608.
  <https://aclanthology.org/2025.emnlp-main.1150/>
  - Chunks whose identifying context lies outside the chunk; the motivation for H1.
- Joren, Zhang, Ferng, Juan, Taly, Rashtchian. *Sufficient Context: A New Lens on Retrieval
  Augmented Generation Systems.* ICLR 2025. <https://arxiv.org/abs/2411.06037>
  - Separates context sufficiency from context use; used to tell H2 apart from H3/H4 and to read D
    against A.
- Hagström, Marjanovic, Yu, Arora, Lioma, Maistro, Atanasova, Augenstein. *A Reality Check on
  Context Utilisation for Retrieval-Augmented Generation.* ACL 2025, pp. 19691–19730.
  <https://aclanthology.org/2025.acl-long.968/>
  - Context use with real, not synthetic, retrieved passages; the motivation for treating real
    other-product distractors (E2) as the rival.
- Wallat, Heuss, de Rijke, Anand. *Correctness is not Faithfulness in Retrieval Augmented
  Generation Attributions.* ICTIR 2025. <https://arxiv.org/abs/2412.18004>
  - Valid citations are not proof that the model used the source; V/CC/CP are kept separate from
    any claim of causal use.
- Yun, Kim. *Beyond One-Shot Expansion: Contrastive Evidence Exploration for Multi-Hop Retrieval.*
  arXiv:2609.07050, 2026 (preprint). <https://arxiv.org/abs/2609.07050>
  - Complementary-evidence coverage beyond one similarity ranking; the context for H2. Its method is
    not used here.
- Liu, Lin, Hewitt, Paranjape, Bevilacqua, Petroni, Liang. *Lost in the Middle: How Language
  Models Use Long Contexts.* TACL 12, 2024. <https://aclanthology.org/2024.tacl-1.9/>
  - Position as a rival explanation whenever packet composition changes.
- Chen et al. *Dense X Retrieval: What Retrieval Granularity Should We Use?* EMNLP 2024.
  <https://aclanthology.org/2024.emnlp-main.845/>
  - Retrieval unit and budget. Equal k is not equal information.

These sources were taken from the Stage 8 research report (GPT 6). The existence, venue and topic
of the first five were checked against the publisher or arXiv pages before writing this report.
Their findings come from other corpora and models and are used as motivation, not as evidence
about this system.

## 18. AI assistance disclosure

- **Stage research reports** (technology, data, architecture/prompts, evaluation set,
  metrics/baseline, hypotheses) were generated with GPT 6 at the user's request; they are kept in
  [docs/](docs/). The RAG-P1 and NR-P1 prompts are used verbatim from the Stage 3–4 report. All
  decisions were the user's and are recorded in [docs/DECISIONS.md](docs/DECISIONS.md).
- **Claude (Claude Opus 5.5, AI coding assistant):** all code, the data audits, the evaluation
  questions and draft gold, the first-pass judgements of model answers, the trace diagnosis, the
  hypothesis cards, the pre-registrations and this report.
- **The user:** every decision, the blind gold review and the second reviews of model answers. The
  user reported using Codex as an assistant in the reviews; this is recorded in the review records.
- **Generator:** `gemini-3.5-flash-lite`, Gemini API free tier.
