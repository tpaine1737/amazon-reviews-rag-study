# Report — A dense RAG pipeline over Amazon Health & Personal Care reviews: baseline, a product-identity weakness, two experiments and a held-out test

All numbers below are recomputed from saved outputs with no new model calls (see
[Reproducing the numbers](#22-reproducing-the-numbers)). A one-page visual summary is in
[results/index.html](results/index.html); open it locally in a browser. The chronology of every decision is in
[RESEARCH_LOG.md](RESEARCH_LOG.md), and the decision records are in
[docs/DECISIONS.md](docs/DECISIONS.md).

## Contents

1. [Summary](#1-summary)
2. [Task, constraints and how the work was done](#2-task-constraints-and-how-the-work-was-done)
3. [Data and corpus](#3-data-and-corpus-corpus-v1)
4. [System and architectural choices](#4-system-and-architectural-choices)
5. [Evaluation set and leakage control](#5-evaluation-set-eval-v1-and-leakage-control)
6. [Metrics and their validity checks](#6-metrics-and-their-validity-checks)
7. [Development baseline](#7-development-baseline-10-dev-questions)
8. [Observed weakness](#8-observed-weakness-product-identity-is-lost-across-the-pipeline)
9. [Four hypotheses and the choice](#9-four-hypotheses-and-the-choice)
10. [Experiment 1](#10-experiment-1--product-coherent-selection-dev)
11. [Experiment 2](#11-experiment-2--distractor-removal-dev)
12. [Final test](#12-final-test-20-held-out-questions-run-once)
13. [Three cases](#13-three-cases)
14. [Failures, regressions and failed runs](#14-failures-regressions-and-failed-runs)
15. [The strongest alternative explanation](#15-the-strongest-alternative-explanation)
16. [What the experiments can and cannot establish](#16-what-the-experiments-can-and-cannot-establish)
17. [Next experiment](#17-next-experiment)
18. [Uncertainty and validity threats](#18-uncertainty-and-validity-threats)
19. [Environment, hardware and runtime](#19-environment-hardware-and-runtime)
20. [API calls and tokens](#20-api-calls-and-tokens)
21. [Limitations and incomplete work](#21-limitations-and-incomplete-work)
22. [Reproducing the numbers](#22-reproducing-the-numbers)
23. [Primary sources](#23-primary-sources-linked-to-the-weakness-and-the-hypotheses)
24. [AI assistance and reused code](#24-ai-assistance-and-reused-code)

## 1. Summary

- **The baseline works, and retrieval is what makes it work.** On the 20 held-out test questions,
  dense RAG scores **A = 0.875** (answer score: 0 / 0.5 / 1 per question). The same generator with
  no retrieval scores **0.00**: it abstains on 15 of 20 questions, withholds a known fact on 16 of
  the 17 questions that have one, and asserts an unsupported answer on all 4 partial or insufficient targets. The paired difference RAG − NR is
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
  - A fell from 0.875 to 0.85 (1 win, 17 ties, 2 losses), a net half-point over 20 questions.
  - Evidence coverage rose: H@5 from 0.82 to 0.88. Grounding rose: G from 0.91 to 0.97.
    Wrong-identity answers fell from 2 to 1.
  - The rule chose the wrong anchor product in 3 of 20 test questions. That is the method's main
    weakness.
  - One E1 "loss" was a correct refusal to use another product's review. B scored higher on that
    question only because the misattributed review happened to say what the unseen correct review
    says. The answer metric rewarded the lucky error, and this report keeps the score as measured.
- **This is a neutral-to-negative result for the intervention and a clear result for the
  diagnosis.** The mechanism is visible on dev and on test (coverage, grounding and identity move
  as predicted). An answer-quality gain is not established.

## 2. Task, constraints and how the work was done

The task was to build a RAG system over at least 25,000 reviews with matching metadata, using free
local embedding and vector-store components and a free-tier generator. Then: build an evaluation
set of at least 30 questions (at least 10 dev and 20 test before any tuning), compare RAG with no
retrieval on at least three quality dimensions, find a weakness, write at least four hypotheses
before intervening, run two linked experiments, test once on held-out data, and report.

**Time.** The assessment budget is 8 hours. The repository was initialised at 08:19 (+03:00). The
final test results were committed at 20:09 and the first full report at 20:15 the same day.
Packaging (evidence snapshot, figures, results page, clean-environment check, the new repository)
ended with the last commit at 21:29, about **13 hours** of wall clock in total. No separate effort
ledger was kept, so the 8-hour budget is **not met** ([section 21](#21-limitations-and-incomplete-work)).

**How the work was organised:**
- Each stage started from a research report (GPT 6), and the user decided every open point.
- Claude implemented and ran the pipeline and drafted the gold and the first-pass judgements.
- The user did the blind gold review and the second reviews of model answers.
- Every stage was committed to git before the next one used it. The pre-registrations precede
  the runs they describe ([RESEARCH_LOG.md](RESEARCH_LOG.md), decision chronology).

The details are in [section 24](#24-ai-assistance-and-reused-code).

![Decision chronology: commits and model runs. Each registration commit precedes the run it describes](figures/fig8_timeline.svg)

## 3. Data and corpus (corpus-v1)

- **Source:** Amazon Reviews 2023, *Health_and_Personal_Care* (McAuley Lab). The raw review and
  metadata files are hashed in [manifests/raw_sources.json](manifests/raw_sources.json).
- **Sample:** a review-level SHA-256 hash sample (seed 42) of 25,000 reviews, plus a 5,000-review
  reserve, after exact-byte deduplication (5,130 duplicates).
  - The sample covers 11,794 products, with 100% metadata match on `parent_asin`.
  - Review-level sampling was chosen after measuring the alternative on the same universe.
    Review-level sampling gives 11,794 products, the largest holding 0.7% of the corpus.
    Product-level draws concentrated the corpus on a few heavily reviewed products: the largest
    held 6.0% in one draw and 11.4% in another
    ([manifests/sampling_comparison.json](manifests/sampling_comparison.json)).
- **Identifiers and text views:** IDs are short (`r000050` for reviews, `m-<parent_asin>` for
  metadata), and each carries its source line locator.
  - `norm-v1`: Unicode, whitespace and HTML normalisation.
  - `exposure-v1`: masks URLs, emails and phone numbers before embedding or display.
  - Corpus fingerprint `2a0795d2…`; every exclusion and duplicate alias is logged under
    [manifests/](manifests/). Policy: [docs/data_policy.md](docs/data_policy.md).
- **Licence:** the dataset has no explicit redistribution licence.
  - The full corpus is rebuilt from checksum-verified sources.
  - The deliverable carries an **evidence snapshot**: the 406 records and 482 chunks that the
    evaluation uses, enough to recompute every metric
    ([evaluation/evidence_snapshot/](evaluation/evidence_snapshot/)).

![Corpus: sampling comparison, reviews per product, and the chunk mix including the 2,524 title-less metadata chunks](figures/fig7_corpus.svg)

## 4. System and architectural choices

![Pipeline: documents, BGE embedding, LanceDB exact search, selection, packing and generation; the experiments change only the selection step](figures/fig9_pipeline.svg)

| Stage | Baseline B |
|---|---|
| Documents | Separate review and metadata documents. Review embedding text = the product title as an identity prefix (≤ 64 BGE tokens) + the review. Metadata = labelled lines (title, features, description, details, listing snapshot). 36,794 documents → 39,585 chunks of ≤ 320 BGE tokens (40-token overlap only inside long texts). |
| Embedding | `BAAI/bge-base-en-v1.5` at revision `a5beb1e3e68b9ab74eb54cfd186867f64f240e1a`; CLS pooling, normalised fp32, query instruction. |
| Index / search | LanceDB 0.40.0, exact cosine (no ANN); 10 candidates recorded. |
| Selection and packing | The 5 nearest chunks, packed as whole groups with response-local labels S1…Sn. A review's product title is shown as a separate "title only" metadata segment. Evidence budget 3,000 tokens; input budget 4,096 (`pack-v1.1`). |
| Generator | `gemini-3.5-flash-lite` (Gemini API free tier, `generateContent`), thinking LOW, 2,048 output tokens, no sampling parameters, JSON output `{answer, answer_status, citations, limitation}`. Prompts RAG-P1 and NR-P1. A validator flags contract problems and never repairs them. First completed response only, at most one transient retry, exact-match cache. |
| No-retrieval baseline NR | Same generator and decoding, NR-P1 prompt, no evidence. |

Settings: [configs/baseline.toml](configs/baseline.toml). The experiment variants differ only in
`retrieval.selection` ([configs/e1_product_coherent.toml](configs/e1_product_coherent.toml),
[configs/e2_distractor_removal.toml](configs/e2_distractor_removal.toml)).

**Why these choices.** The full records are in [docs/DECISIONS.md](docs/DECISIONS.md).

- **Separate review and metadata documents.**
  - Each source type keeps its own provenance, so a "review + metadata" question can be checked
    for needing both.
  - Copying full metadata into every review would have duplicated text and mixed sources inside
    one citation.
- **Product title as an identity prefix on reviews.**
  - Reviews rarely name the product, so without the title a product-specific query would reach a
    review only through its wording.
  - The title is shown to the model as its own labelled segment. A citation therefore still points
    at one source.
  - The prefix is not repeated on metadata continuation chunks, which later turned out to matter
    (H1).
- **BGE-base, pinned, with no model bake-off.**
  - It is open, English, 768-dimensional with a 512-token limit, and runs at about 200 texts/s on
    the laptop's MPS.
  - The assessment rewards investigating a weakness, not ranking embedders.
  - The pinned revision makes the index rebuildable.
- **Exact search.** 39,585 vectors are cheap to scan exhaustively. Exact search removes
  ANN-recall loss as a possible explanation for any failure.
- **10 recorded candidates, k = 5, whole groups, 3,000-token budget.**
  - The packet is small enough for a free-tier lite model.
  - Whole groups keep spans intact.
  - Recording ranks 6–10 made later diagnosis possible; E1 uses exactly these candidates.
- **Generator.**
  - `gemini-3.8-flash` was the first choice, but this account's free tier allows it only 20
    requests per day, which cannot carry about 150 planned calls.
  - `gemini-3.5-flash-lite` allows 500 per day, so it was used for every condition, including NR,
    as the task requires.
  - No sampling parameters are sent; the first completed answer is kept.
- **JSON contract and a validator that never repairs.** `answer_status`, `citations` and
  `limitation` make abstention and citation measurable. Never repairing or re-asking means no
  hidden quality retries.
- **No reranker, query rewriting or hybrid search in the baseline.** Every component that is not
  there is one less explanation to rule out when a weakness appears.

## 5. Evaluation set (eval-v1) and leakage control

- **Design:** 30 questions, 10 dev and 20 test.
  - Categories: metadata lookup 5, single-review lookup 5, review + metadata 8, multi-review
    synthesis 6, evidence limits 6.
  - Answerability: 24 answerable, 2 partial, 4 insufficient. Partial and insufficient questions
    carry an expected behaviour ("say it is not established") instead of a fact.
- **Construction:**
  - Claude drafted each question evidence-first from the canonical records of one product.
  - Each question has atomic required facts with exact evidence spans (normalised coordinates),
    OR-of-AND sufficient evidence sets, joint-necessity checks for review + metadata questions and
    scope audits for partial and insufficient ones.
  - Rules: [evaluation/annotation_guidelines.md](evaluation/annotation_guidelines.md).
- **Checking:**
  - Machine checks: every quote equals its span in the canonical text; sets reference existing
    evidence and cover every fact; category, answerability and count invariants hold.
  - Then the user's blind second pass: their own answerability and answer first, then the draft
    revealed. The user reported using Codex as an assistant at one point; this is recorded.
  - Blind answerability agreement 30/30; 29 accepted; one evidence span extended so it supports
    the whole fact.
  - Frozen as eval-v1 ([evaluation/evaluation_manifest.json](evaluation/evaluation_manifest.json))
    before any model run.

**Leakage control between dev and test:**

1. **The split unit is the product.** Products are assigned to dev or test by SHA-256 of
   `parent_asin` (seed 42, mod 3): 3,839 products in the dev pool and 7,955 in the test pool. Each
   question uses one product, and no product appears in both sets.
2. **Both sets were frozen before any system output existed** (manifest SHA-256 hashes).
3. **Until the final run, only the test set's counts and question IDs were read**, for planning:
   the call budget and the second-review control sample, which was chosen by hashing IDs. No test
   question went through retrieval or generation before the registered final run.
4. **Every development decision used dev records only:** the weakness, the hypotheses, the E1 and
   E2 designs and the choice of approach.
   - The approach and the test protocol were committed before any test retrieval (`3080800`).
   - Nothing was changed after the test.
5. **Shared corpus.** Test products stay in the corpus because retrieval must be able to find
   them. This is shared data, not leakage of questions or answers.
6. **Caveats:**
   - Claude drafted both sets.
   - Five products were partly discussed in chat before the blind review
     ([evaluation/blinding_notes.json](evaluation/blinding_notes.json)). This concerns the blindness
     of the gold review, not dev–test leakage.

## 6. Metrics and their validity checks

The specification is [evaluation/metric_spec.md](evaluation/metric_spec.md) and the rubric is
[evaluation/judgment_rubric.md](evaluation/judgment_rubric.md). Scores are computed by `scorer-v1`
from saved judgements.

- **Retrieval:**
  - **H@5:** at least one registered sufficient set is fully visible in the condition's selected
    5 groups.
  - **C:** best partial coverage.
  - **D:** the same test on the packet that was actually delivered.
- **Answer A (0 / 0.5 / 1):**
  - 1 = every required fact is present with its qualifiers, every unresolved target is bounded,
    and there is no material error (E) or unverifiable extra claim (U).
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
  the leave-one-out range. No p-values or confidence intervals on a 10/20 purposive set (an
  exploratory bootstrap added during packaging is reported separately in section 18).
- **Why these metrics:**
  - H@5/C/D separate "the evidence was never found" from "it was found but not delivered".
  - A separates answer quality from citations, and G separates support from correctness. A correct
    answer can be unsupported, and a supported claim can be about the wrong product.
  - The behaviour rates catch the two failure modes a plain accuracy number hides: refusing when
    the answer exists, and answering when it does not.
- **Who judged:**
  - Claude did the first pass, from a condition-masked correctness view and a separate packet view.
    Because Claude ran the pipeline, the judgements are not truly blind.
  - The user did a mandatory second review of every row with E or U = 1, every partial or
    insufficient question, a control sample of one question per category, and every variant row
    that differs from B.
  - Disagreements were resolved against the sources. Old and new labels are kept in
    `judge.resolution`.

**Checking that the metrics measure what we intend:**

- **Synthetic validity suite** ([evaluation/metric_sanity_checks.json](evaluation/metric_sanity_checks.json),
  `scripts/run_sanity_checks.py`). 31 hand-built cases with expected values cover:
  - retrieval: R01–R12, including OR-of-AND sets, masked spans and "D cannot exceed H";
  - answer, grounding and behaviour: S01–S16, including partial credit, unresolved-target handling,
    invalid labels, zero-claim answers and pending judgements;
  - aggregation: G01–G02.

  Eight adapter checks run on real chunks and packets. They test span visibility, masking, that an
  identity title does not expose metadata features, and the D ≤ H precondition. All pass: 31/31 and
  8/8.
- **Mutation test.** The label-validity check was broken on purpose (every label counted as
  valid), and the suite did not notice. Case S16 (a label not in the delivered packet) was added
  and now catches it.
- **Invariants checked on every change:**
  - B's packets reproduce byte for byte after each code change.
  - E1 selections reproduce.
  - Scores from the evidence snapshot equal scores from the full corpus, byte for byte.
- **Semantic labels.** Every row gets Claude's first pass; the user second-reviews the rows the
  rubric requires (the judging rule above), and every disagreement is resolved against the source and
  kept on record:

  | Run | Disagreements |
  |---|---|
  | Dev baseline | 2 |
  | E1 | 1 |
  | E2 | 0 |
  | Final test | 9 |

  On the test, the second review withdrew a lenient "core proposition" credit that Claude's first
  pass had given; the rubric forbids tolerances invented after seeing outputs. A scan of the dev
  judgements found no such credit.
- **Known limits of the metrics:**
  - A scores corpus truth, so an answer that is right for the wrong reason can outscore a correct
    abstention (case 2).
  - G and CC/CP measure textual support, not causal use of a source (Wallat et al., 2025).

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

![Identity weakness: the stage where evidence is lost on dev, wrong-identity answers by condition, and E1's anchor accuracy](figures/fig6_identity.svg)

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

**What would challenge each hypothesis.** For every hypothesis, the pre-registration recorded the
counter-evidence already seen in the dev traces and the strongest rival explanation. Explicit
falsifiers were registered **only for H2**, as part of the E1 pre-registration. The H1, H3 and H4
lines below were written for this report after the test; they follow from each card's minimal test
but were not registered in advance ([section 21](#21-limitations-and-incomplete-work)).
- **H2 (registered):** the selector brings the gold in, yet the answer still misses the fact; or the
  distractors leave, yet the misattribution remains; or A or H@5 falls on any question.
- **H1 (written after the test):** the title is added, yet the gold chunk still does not reach the
  top 10.
- **H3 and H4 (written after the test):** the format or instruction changes, yet the wrong-identity
  claims remain.

Selection used the Stage 8 rubric (evidence, testability, rival control, feasibility and
relevance, weighted 30/25/20/15/10). Claude's scores were H2 71.25, H4 68.75, H1 63.75 and H3 62.5, and the
user chose H2. It is the only hypothesis whose traces cover both retrieval and generation, and it
needs no re-embedding.

The four cards (mechanism, support, counter-evidence, minimal test, primary endpoint, rival), H2's
predictions and falsifiers, the regression triggers and the baseline hashes were committed
**before any intervention code existed** (commit `73b264c`):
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

![Retrieval, answer and grounding metrics for B, E1 and E2 on dev and test](figures/fig2_metric_profile.svg)

**What each selector actually sent** (dev and test). E2 is almost product-pure (0.94 of the selected chunks on dev and
0.85 on test come from the asked product, against 0.54 and 0.44 for B), but it packs about half the evidence
(3.0 and 2.2 groups, against 5). E1 keeps B's packet size, and the asked product's share rises only a little on
average (0.58 and 0.49): most E1 packets equal B's (7 of 10 on dev, 12 of 20 on test), and a wrong anchor fills
slots with another product.

![Packet composition: the asked product's share of the selected chunks, groups packed, evidence tokens and distinct products per packet](figures/fig12_packet_composition.svg)

**Category-level A on dev** (2 questions per category):

| Category | B | NR | E1 | E2 |
|---|---|---|---|---|
| Metadata lookup | 1.00 | 0.00 | 1.00 | 1.00 |
| Single review | 1.00 | 0.00 | 1.00 | 1.00 |
| Review + metadata | 0.75 | 0.25 | 0.75 | 0.75 |
| Multi-review | 0.50 | 0.00 | 0.75 | 0.75 |
| Evidence limits | 1.00 | 0.50 | 1.00 | 1.00 |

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

![Answer score A by condition on dev and test, with paired differences](figures/fig1_answer_scores.svg)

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

![Per-question paired differences in A on dev and test](figures/fig3_paired_deltas.svg)

![Paired win / tie / loss counts on A for each comparison, dev and test](figures/fig10_paired_outcomes.svg)

**Category A (B / NR / E1 / E2):**

| Category | B | NR | E1 | E2 |
|---|---|---|---|---|
| Metadata lookup | 1.00 | 0.00 | 1.00 | 1.00 |
| Single review | 0.83 | 0.00 | 0.67 | 0.33 |
| Review + metadata | 0.92 | 0.00 | 0.92 | 0.92 |
| Multi-review | 0.63 | 0.00 | 0.75 | 0.63 |
| Evidence limits | 1.00 | 0.00 | 0.88 | 1.00 |

![Answer score by category on dev and test](figures/fig4_category_A.svg)

![Abstention behaviour on the test set](figures/fig5_behaviour.svg)

![Self-reported answer status and answer length per condition](figures/fig15_status_length.svg)

**Reading.**
- The mechanism signature repeats on unseen data. Coverage rises (+1/17, q-b1fa0d3b), grounding
  rises (mean G 0.91 → 0.97; the paired ΔG over the 16 questions where both are scored is +0.03)
  and wrong-identity answers fall (2 → 1).
- The answer-level gain does not repeat. E1 ties B on 17 questions, gains on 1 and loses on 2.
- A difference of −0.025 is a net half-point over 20 questions (one win of +0.5, two losses of
  −0.5). The leave-one-out range [−0.05, 0.00] reaches zero, so the test supports neither an
  improvement nor a reliable degradation in A.
- E2 is clearly worse. With no backfill, a wrong anchor removes all of the asked product's
  evidence.

![Dev to test for each condition: E1's gains in H@5 and G held on test, its gain in A did not](figures/fig11_dev_to_test.svg)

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

**Case 2 — q-36a66ed7 (test, single review): identity behaviour versus the answer metric. This is
evidence against reading A alone.**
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

**Case 3 — q-02782835 (test, single review): the anchor rule's failure mode. This is evidence
against the approach.**
- *"What caution does a reviewer give about taking down the Finypa mermaid latex balloon set?"*
- Another balloon set had more chunks among the 10 candidates, so it became the anchor.
- E1 still answered correctly (A = 1), because the gold review was rank 1 and entered through a fill
  slot.
- E2 dropped every non-anchor chunk, removing the gold review. It abstained ("the supplied evidence
  does not mention any caution…"), so A = 0 and H@5 = 0.
- The same failure on a question whose gold sits outside the anchor's chunks would hurt E1 too.
  Counting chunks is a weak signal of which product a question is about.

## 14. Failures, regressions and failed runs

**Regressions:**
- E1's answer-level gain on dev (+0.05) did not replicate on test (−0.025); the dev gain came from
  one question.
- E1 test losses: q-36a66ed7 (correct refusal scored below a lucky misattribution) and q-4ee1240d
  (a new identity error in the limitation text).
- E2 test losses: q-02782835 (gold removed by a wrong anchor), q-23206fb3 (a new attribution
  overreach in a fresh sample) and q-36a66ed7 (misattribution plus an invented claim).
- The anchor heuristic was wrong in 1 of 10 dev and 3 of 20 test questions. It also assumes
  single-product questions, so a comparison question would be harmed by design.

**When the anchor fails.** Over all 30 questions, the anchor was another product only when the asked
product had 1 or 2 of the 10 candidates (all 4 wrong-anchor cases). When it had 3 or more, the count
rule always found it. This is the condition the oracle pre-check in [section 17](#17-next-experiment)
builds on.

![E1 anchor diagnostic: the asked product's candidates against the anchor product's candidates, by whether the anchor was correct](figures/fig13_anchor_diagnostic.svg)

**New errors in fresh samples:** dev q-966ed90a (E1 scope error); test q-23206fb3 (E2) and
q-4ee1240d (E1). With one sample per condition, some differences are sampling variation.

**Citation format:** CC fell in E1 (test 0.76) and in E2 (dev 0.67), because some answers carry no
bracketed inline labels.
The validator's records show it directly: a third of E2's non-abstaining dev answers and a fifth of
E1's non-abstaining test answers carry no inline `[S]` label, the highest share in each split.

![Citation behaviour: non-abstaining answers with no inline label, and answers flagged citation_list_mismatch](figures/fig14_citation_behaviour.svg)

**Failed runs and abandoned attempts:**
- **OpenCode GLM-5.3-Flash "free":** 1 call returned HTTP 403 `FreeTierError` (usable only inside
  the OpenCode client). Rejected before any baseline.
- **`gemini-3.8-flash`:** this account's free tier allows 20 requests per day, too few for about
  150 planned calls. Switched to `gemini-3.5-flash-lite` before any baseline run.
- **E1 dev:** one request got a transient HTTP 503 ("high demand") and succeeded on its single
  allowed retry.
- **No run ended in a terminal failure.** Every planned row of the dev baseline, E1, E2 and the
  final test (120 rows, 100 of them new requests and 20 exact reuses) completed, and the one transient 503 was retried
  once. All RAG packets were delivery-confirmed, and no response was contract-unusable.
- **Bugs found before they could affect results:**
  - The URL mask swallowed trailing punctuation; fixed and the corpus rebuilt before any index.
  - A truncated identity prefix could hide the full title (`pack-v1.1`, fixed before any run).
  - The validity suite's label gap (S16).
  - The runner sent requests faster than the 15-RPM free tier allows; pacing was added before the
    dev baseline without changing any request.

**Not addressed:** H1 (title-less metadata chunks), so q-719acc65 still fails. One test question
(q-36a66ed7) has a gold review that no condition retrieved.

## 15. The strongest alternative explanation

**Finding on dev: misattributions come from other-product distractors in the packet.**
- **Strongest alternative:** any change to the packet's composition, length or order changes the
  answer, through prompt sensitivity or sampling, regardless of product identity.
- **What speaks against it:** E2 changed the packets of 9 questions and removed exactly the
  predicted misattributions, while the per-question predictions for the other questions held.
- **What it cannot rule out:** each condition was sampled once, and E2 also changed packet length
  and position. The alternative is weakened, not excluded.

**Finding on test: E1 raises coverage and grounding but not answer quality.**
- **Strongest alternative:** single-sample generation variance.
  - Both E1 losses come from fresh samples on changed packets: an extra identity claim in one
    limitation, and a refusal where B's sample made a lucky misattribution.
  - With 17 ties and a net difference of one half-point, resampling alone could produce a gap of
    this size in either direction.
- **Secondary alternatives:**
  - The anchor heuristic adds its own noise (3/20 wrong anchors).
  - A's corpus-truth design scores a correct refusal below a lucky misattribution (case 2).

## 16. What the experiments can and cannot establish

**They can establish, for these 30 questions and this generator:**
1. Retrieval is essential for these questions: B − NR = +0.875 on test (20/20 questions), +0.70 on
   dev.
2. All of RAG's dev answer losses are product-identity failures, each with a located first stage
   of loss.
3. On dev, removing other-product distractors removes the observed misattributions (E2). Adding
   the anchor product's lower-ranked evidence restores the missing coverage (E1 on dev, and on test
   q-b1fa0d3b).
4. A chunk-count anchor is wrong often enough (3 of 20 test questions) to make the selection rule a
   risk in itself.

**They cannot establish:**
1. That product-coherent selection improves answer quality in general: the test A difference is
   −0.025 with 17 ties.
2. How much of any difference is sampling variance, since each condition was sampled once.
3. That the model *used* the sources it cites; citations and support are not causal use.
4. Effect sizes for Amazon products at large: the sets are small and purposive.
5. Anything about H1, H3 or H4, which were not run.

## 17. Next experiment

**Proposal (not run): an oracle-anchor diagnostic.**
- The design comes from a GPT 6 research report
  ([docs/next-experiment-research-report-tr.md](docs/next-experiment-research-report-tr.md)),
  evaluated against the saved traces before inclusion.
- The user chose it, with the offline pre-check below added.

**Why this experiment.** E1's main failure is its anchor: wrong in 1 of 10 dev and 3 of 20 test
questions. Before building an automatic question-to-product resolver, it is cheaper and more
informative to ask a prior question: if the anchor were correct, would this pipeline actually use
it?

**Exploratory observation** (post-hoc, computed on the spent test traces by
[`scripts/oracle_anchor_precheck.py`](scripts/oracle_anchor_precheck.py); not a result and not used
for tuning):
- **The four wrong-anchor cases** are dev q-a2096f94 and test q-02782835, q-36a66ed7 and
  q-4ee1240d.
  - In each, the wrong anchor had 2–3 of the 10 candidates and the asked product 1–2, all already
    among B's 5 nearest.
  - With the correct anchor, E1's selection would equal B's 5 nearest in all four.
- **Both E1 test losses (q-36a66ed7, q-4ee1240d) are wrong-anchor cases.** With the correct anchor
  their packets would have been identical to B's.
- **Implication:** where the chunk-count rule fails, the asked product is under-represented among
  the candidates.
  - There a correct anchor mainly *undoes* E1's damage (returns to B); it does not add evidence.
  - The "more same-product evidence" path needs a target with several candidates, which is where
    the count rule is usually right already.
  - The experiment below is designed so that both readings can be told apart.

**Design** (GPT 6's protocol with our pre-check):

| Element | Specification |
|---|---|
| Hypothesis NX1 | When the asked product is identifiable and among the 10 candidates but E1 anchors on another product, replacing *only* the anchor with the annotated target `parent_asin` increases the required facts that are answered correctly for the target and supported by delivered target evidence. It must do so without new identity or scope errors. |
| Conditions | **C** = frozen E1. **T** = the same E1 with anchor := the target `parent_asin` when it occurs among the 10 candidates (otherwise as C). Same candidates, fill rule, packing, prompt and generator. The oracle knows only the target product: no facts, spans or documents. This is a diagnostic, not a deployable resolver. |
| Questions | 8 new, product-disjoint questions (none of the 30 eval-v1 products or their near-duplicates), each with exactly 2 required facts (one metadata, one review). 4 **active** questions (E1 anchor wrong; target evidence for at least 1 fact among the 10) and 4 **controls** (E1 anchor right, so C and T must send byte-identical requests). Order fixed by SHA-256 of `next-anchor-v1\|seed=43\|family_id`. Recruitment stops at 24 candidate questions or 60 minutes; if the quota is not met, nothing is generated (`insufficient_activation_within_budget`), and that is not a refutation. |
| **Our pre-check** | Before any generation, compute the C, T and B packets offline for every recruited question, and record whether T = B, T = C or T is new. The reading of each class is fixed in advance. **T = B** tests whether removing a wrong anchor restores B's quality. **T new** tests whether a correct anchor adds target evidence. Given the observation above, most active cases are expected to fall in T = B. |
| Repeats | 3 fresh responses per question and condition = 48 generation calls (+ at most 8 technical retries). No response cache across repeats, balanced C/T order, first completed response per slot, no quality retries. |
| Primary endpoint | **C_target** = required facts stated correctly, about the target product and supported by delivered target evidence, divided by 2. It is averaged over the 3 repeats per question. The primary effect is the mean T − C over the 4 active questions; the controls are reported separately. |
| Secondary | Wrong-identity claims in `answer` and `limitation`; A (original definition, without rewriting historical scores); H@5 and D on each condition's own selection; G and V/CC/CP; E/U; FA; tokens and groups. |
| Prediction | T − C > 0 on the active questions. Zero systematic difference on the controls, where any difference measures sampling variability. |
| Decision rules (fixed in advance) | **Support:** the mean rises, at least 3 of 4 active questions are positive, and no new error type appears. **Against anchor correction as a sufficient remedy:** target evidence is delivered but C_target does not rise; this raises the priority of H3/H4. **Activation or measurement limit, not a refutation:** the packets are unchanged or the quota is unmet. **Mixed gain:** C_target rises together with any new identity, material or scope error. |
| Strongest rival | The remaining errors are attribution failures in generation (q-4ee1240d's limitation), not selection. The measurement rival is sampling variance, addressed by the repeats and the identical-request controls. |
| Cost | At most 56 generation attempts (free tier); no re-embedding or new index; about 4 hours, mostly question writing and review. |

**Why not the alternatives first:**
- **H1** (title on metadata continuation chunks) needs re-embedding and targets a different failure
  (q-719acc65).
- **H3/H4** (product identity in the packet or the prompt) are cheap and come next if the oracle
  delivers the right evidence but answers still misattribute it.
- **A query-aware resolver** should follow only once the oracle shows that the pipeline benefits
  from a correct anchor.
- **A larger k or a reranker** would add more other-product evidence along with any gain.

**Sources for this design** (each checked against the publisher or arXiv page):
- AmbER (Chen et al., ACL 2021): retrievers confuse same-name entities.
- Deceptive Grounding (Caruzzo et al., arXiv 2026, preprint): real evidence attributed to the
  wrong entity passes citation checks.
- Knowledge selection (Li & Ouyang, Findings of EMNLP 2025): removing distractors helps only if
  recall is kept.
- LongTailQA (Xion et al., LREC 2026): disambiguation and gold-context conditions as diagnostics.

Full citations are in [section 23](#23-primary-sources-linked-to-the-weakness-and-the-hypotheses).

## 18. Uncertainty and validity threats

- **Small, purposive sets:** 10 dev and 20 test questions. No inferential statistics in the
  registered analysis. Each question is its own leave-one-out group.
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
- **Generator drift:** a hosted model can change behind a stable name. Every response records the
  returned model version and the request fingerprint.

**Exploratory addition, outside the pre-registered metric spec.** The spec reports no confidence
intervals, and the conclusions above do not rely on any. To show how far a 20-question mean can move,
a question-level bootstrap of the paired test differences in A was added after the test, during
packaging (10,000 resamples of the 20 questions with replacement, seed 42;
[analysis/exploratory_bootstrap.json](analysis/exploratory_bootstrap.json)):

| Comparison | Observed mean Δ | 2.5–97.5% of resampled means | Share of resamples above 0 |
|---|---|---|---|
| E1 − B | −0.025 | [−0.10, +0.05] | 18% |
| E2 − B | −0.075 | [−0.225, +0.05] | 8% |
| B − NR | +0.875 | [+0.775, +0.95] | 100% |

The E1 − B and E2 − B ranges both span zero. For E1 − B this agrees with the leave-one-out range
[−0.05, 0.00]; for E2 − B the leave-one-out range [−0.11, −0.03] stays below zero, so the two views
differ there and E2 is read as worse, not as unchanged. The B − NR
range is far from zero. The questions were chosen purposively, not sampled at random, so these ranges
describe resampling variability only and are not population confidence intervals.

![Exploratory bootstrap of the paired test differences in A (not pre-registered)](figures/fig17_bootstrap_exploratory.svg)

## 19. Environment, hardware and runtime

| Item | Value |
|---|---|
| Machine | Apple M5, 10 cores, 16 GB RAM, macOS 27.0.1 (arm64) |
| Software | Python 3.12.14, uv, torch 2.14.1 (MPS), sentence-transformers 6.1.0, transformers 5.20.1, lancedb 0.40.0, google-genai 2.31.0 (`uv.lock`; CPU-only torch wheels on Linux) |
| Embedding throughput | MPS about 200 texts/s at batch 32; CPU about 90–106 texts/s. CPU and MPS vectors agree to cosine 0.9999999 ([manifests/embedding_pilot.json](manifests/embedding_pilot.json)) |
| Corpus build | 9.0 s ([manifests/build_record.json](manifests/build_record.json)) |
| Dev baseline run | 1 min 40 s (10 retrievals + 20 generation calls) |
| E1 / E2 runs | 26 s (3 new requests, 7 reused) / 50 s (9 new requests) |
| Final test run | 5 min 6 s (60 retrievals, 68 new requests, 12 reused) |
| API latency | median 1.28 s, max 10.65 s over 107 logged generation requests; requests paced at ≥ 4.5 s for the 15-RPM free tier |

**Clean-environment reproduction** (measured on the same machine in a fresh clone of the delivered
repository, with no `data/`, no `.env` and no API key; `uv` had a warm package cache, so a cold
install will spend extra time downloading wheels):

| Step | Wall time | Check |
|---|---|---|
| `uv sync --locked` | 1.2 s | 75 packages |
| Sanity suite + all scoring from the evidence snapshot | under 1 s per command | 31/31 + 8/8; every recomputed file byte-identical (`git status` clean) |
| `download_data.py` | 24.3 s | raw SHA-256 match |
| `rag_assessment.corpus` | 8.9 s | corpus fingerprint `2a0795d2…` matches |
| `rag_assessment.documents` | 30.4 s | document and chunk hashes match |
| `rag_assessment.index` (MPS) | 6 min 17 s | `vectors_sha256` matches, so the embeddings are byte-identical |
| `selftest_baseline.py` | 10.4 s | 10/10 |
| All scoring from the rebuilt full data | about 1 s per command | byte-identical to the committed files |
| `make_figures.py` + `make_results_page.py` | 2.2 s | figures byte-identical |

No API call was made: `runs/api_ledger.jsonl` stayed at 111 lines.

## 20. API calls and tokens

| Purpose | Requests | Prompt tokens | Output tokens |
|---|---|---|---|
| Gemini smoke test (`runs/smoke-20261019T070449Z`) | 5 | 1,668 in total | (included) |
| Technical check | 6 | 6,265 | 506 |
| Token calibration (countTokens, no generation) | 4 | 3,427 | 0 |
| Dev baseline (B + NR) | 20 | 21,164 | 1,790 |
| E1 (dev) | 4, including one 503 and its retry | 4,159 | 354 |
| E2 (dev) | 9 | 10,575 | 817 |
| Final test (B, NR, E1, E2) | 68 (80 rows; 12 reused) | 76,347 | 5,684 |
| **Gemini total** | **116** (111 in [runs/api_ledger.jsonl](runs/api_ledger.jsonl) + 5 smoke) | | |
| OpenCode Zen (rejected probe) | 1 (HTTP 403) | | |

- No judge model was called through any API: judgements were written by Claude in the working
  session and second-reviewed by the user.
- No thinking tokens were reported for any request (`thinking_level=LOW` was accepted).
- Latency does not grow with prompt size in this range; most requests take 1–2 s. On test, E2's
  prompts are about a third smaller than B's and E1's, at a lower answer score.

![Prompt tokens against latency for every new request, and mean test prompt tokens per question](figures/fig16_tokens_latency.svg)

## 21. Limitations and incomplete work

- **Time:** about 13 hours of wall clock (08:19–21:29 by the git timestamps, including about
  1 h 15 min of packaging after the first full report) against an 8-hour budget, with no separate
  effort ledger.
- **Falsifiers for H1, H3 and H4 were not pre-registered.** The pre-registration recorded their
  counter-evidence and strongest rival only; the challenge criteria in section 9 were written
  after the test. H2, the hypothesis that was tested, has registered falsifiers.
- **Untested hypotheses:** H1 (title-less metadata chunks), H3 (inline product title) and H4
  (identity-check instruction). The next experiment ([section 17](#17-next-experiment)) is a
  proposal; it was not run.
- **The anchor heuristic** of the selected approach is weak: wrong in 3 of 20 test questions, and
  it assumes single-product questions.
- **No repeated sampling,** so variance cannot be separated from method effects.
- **No inter-annotator agreement:** one human second reviewer, who used an AI assistant at times.
- **Full corpus not redistributed:** it is rebuilt from checksum-verified sources, and only the
  evidence snapshot ships.

## 22. Reproducing the numbers

No new generation call is needed.

**Fast path: recompute every reported metric from the evidence snapshot** (no download, no API key):

```bash
uv sync --locked
uv run python scripts/check_reproduction.py           # all of the below, plus a hash comparison: "11/11 files identical"
uv run python scripts/run_sanity_checks.py            # metric validity suite (31/31) and adapters (8/8)
uv run python -m rag_assessment.baseline score        # dev B / NR  -> analysis/development_summary.json
uv run python -m rag_assessment.experiments score E1  # -> runs/e1_product_coherent_dev/comparison_with_B.json
uv run python -m rag_assessment.experiments score E2  # -> runs/e2_distractor_removal_dev/comparison_with_B.json
uv run python -m rag_assessment.final_test score      # -> runs/final_test/final_test_summary.json
```

**Full rebuild:**

```bash
uv run python scripts/download_data.py                # raw files, SHA-256 checked against manifests/raw_sources.json
uv run python -m rag_assessment.corpus                # deterministic rebuild of corpus-v1 (fingerprint must match)
uv run python -m rag_assessment.documents             # documents and chunks (hashes in manifests/documents_manifest.json)
uv run python -m rag_assessment.index                 # BGE embeddings + LanceDB table (hashes in manifests/index_manifest.json)
```

When `data/` exists, scoring uses the full corpus; otherwise it uses the snapshot. Both give
byte-identical outputs. Both paths were verified in a fresh clone; timings are in
[section 19](#19-environment-hardware-and-runtime).

**Checking the commit order from the ZIP:** the ZIP carries `git-history.bundle`, the full history
of the repository. `git clone git-history.bundle history && git -C history log --date=iso
--format='%h %ad %s'` lists every commit with its timestamp, so the registration commits
(`73b264c`, `6f47490`, `3080800`) can be seen to precede the runs they describe.

**Figures and the results page:** `uv run python scripts/make_figures.py` rebuilds `figures/` (17
figures, deterministic SVG) and the exploratory bootstrap file; `uv run python scripts/make_results_page.py`
then rebuilds `results/index.html`. Both read only saved files.

**Saved records per run:** retrieval traces (10 candidates and the selection, with the anchor and
the original and selected ranks), exact packets, responses with every attempt, run manifests with
config and code hashes, judgements with resolutions, and the second-review exports.

## 23. Primary sources linked to the weakness and the hypotheses

- Conti, Faysse, Viaud, Bosselut, Hudelot, Colombo. *Context is Gold to find the Gold Passage:
  Evaluating and Training Contextual Document Embeddings.* EMNLP 2025, pp. 22594–22608.
  <https://aclanthology.org/2025.emnlp-main.1150/>
  - Chunks whose identifying context lies outside the chunk; the motivation for H1.
  - It applies here because our metadata continuation chunks lack the title. Its contextual
    training method is not used.
- Joren, Zhang, Ferng, Juan, Taly, Rashtchian. *Sufficient Context: A New Lens on Retrieval
  Augmented Generation Systems.* ICLR 2025. <https://arxiv.org/abs/2411.06037>
  - Separates context sufficiency from context use. It is why D (delivered sufficiency) is read
    against A, and why q-966ed90a (a sufficient packet with a wrong answer) is treated as a
    generation failure.
- Hagström, Marjanovic, Yu, Arora, Lioma, Maistro, Atanasova, Augenstein. *A Reality Check on
  Context Utilisation for Retrieval-Augmented Generation.* ACL 2025, pp. 19691–19730.
  <https://aclanthology.org/2025.acl-long.968/>
  - Context use measured with real rather than synthetic passages. It motivated testing real
    other-product distractors (E2) instead of synthetic conflicts.
- Wallat, Heuss, de Rijke, Anand. *Correctness is not Faithfulness in Retrieval Augmented
  Generation Attributions.* ICTIR 2025. <https://arxiv.org/abs/2412.18004>
  - Valid citations are not proof that the model used the source. V/CC/CP are kept separate from
    any claim of causal use.
- Yun, Kim. *Beyond One-Shot Expansion: Contrastive Evidence Exploration for Multi-Hop Retrieval.*
  arXiv:2609.07050, 2026 (preprint). <https://arxiv.org/abs/2609.07050>
  - Complementary-evidence coverage beyond one similarity ranking; the context for H2. Its method is
    not used here.
- Xiong, Li, Iyer, Du, Lewis, Wang, Mehdad, Yih, Riedel, Kiela, Oğuz. *Answering Complex
  Open-Domain Questions with Multi-Hop Dense Retrieval.* ICLR 2021. <https://arxiv.org/abs/2009.12756>
  - Evidence spread across several passages needs more than one nearest-neighbour ranking; cited
    in the H2 card. Its iterative retrieval is not used here.
- Liu, Lin, Hewitt, Paranjape, Bevilacqua, Petroni, Liang. *Lost in the Middle: How Language
  Models Use Long Contexts.* TACL 12, 2024. <https://aclanthology.org/2024.tacl-1.9/>
  - Position as a rival explanation whenever packet composition changes. Our packets are short
    (≤ 3,000 tokens), so its long-context effect may be weak here.
- Chen et al. *Dense X Retrieval: What Retrieval Granularity Should We Use?* EMNLP 2024.
  <https://aclanthology.org/2024.emnlp-main.845/>
  - Retrieval unit and budget. Equal k is not equal information.

**Sources for the next experiment ([section 17](#17-next-experiment)):**

- Chen, Gudipati, Longpre, Ling, Singh. *Evaluating Entity Disambiguation and the Role of Popularity
  in Retrieval-Based NLP* (AmbER). ACL 2021, pp. 4472–4485. <https://aclanthology.org/2021.acl-long.345/>
  - Retrievers prefer the popular entity among same-name entities. It supports treating product
    identity separately from chunk counts. Wikipedia entities, not Amazon products.
- Caruzzo, Yoo, Kim. *Deceptive Grounding: Entity Attribution Failure in Clinical
  Retrieval-Augmented Generation.* arXiv:2607.09349, 2026 (preprint, not peer-reviewed).
  <https://arxiv.org/abs/2607.09349>
  - Answers built from real evidence about the wrong entity pass faithfulness and citation checks.
    This mirrors our q-36a66ed7 and q-4ee1240d. The setting is clinical and largely adversarial.
- Li, Ouyang. *How Does Knowledge Selection Help Retrieval Augmented Generation?* Findings of
  EMNLP 2025, pp. 4104–4121. <https://aclanthology.org/2025.findings-emnlp.218/>
  - Selection helps only if it keeps the needed knowledge (recall); for this reason C_target is
    read together with delivered evidence. The setting is Wikipedia tasks with other models.
- Xion, Hadler, Cofala, Idahl, Roy, Nejdl. *LongTailQA: Benchmarking LLMs and RAG Models on
  Disambiguated Long-Tail Entities.* LREC 2026, pp. 5182–5191. <https://aclanthology.org/2026.lrec-1.405/>
  - Disambiguated questions and gold-context conditions used as diagnostics. It informs the oracle's
    role and the requirement that new questions name their product unambiguously.

The sources for the weakness and the hypotheses were taken from the Stage 8 research report (GPT 6). The existence, venue and topic
of the first five were checked against the publisher or arXiv pages before writing this report.
Their findings come from other corpora and models (Wikipedia QA, claim verification, open models)
and are used as motivation, not as evidence about this system.

## 24. AI assistance and reused code

- **Stage research reports** (technology, data, architecture/prompts, evaluation set,
  metrics/baseline, hypotheses, next experiment) were generated with GPT 6 at the user's request;
  they are kept in [docs/](docs/). All decisions were the user's and are recorded in
  [docs/DECISIONS.md](docs/DECISIONS.md).
- **Claude (Claude Opus 5.5, AI coding assistant):** all code, the data audits, the evaluation
  questions and draft gold, the first-pass judgements of model answers, the trace diagnosis, the
  hypothesis cards, the pre-registrations and this report.
- **The user:** every decision, the blind gold review and the second reviews of model answers. The
  user reported using Codex as an assistant in the reviews; this is recorded in the review records.
- **Generator:** `gemini-3.5-flash-lite`, Gemini API free tier.
- **Reused code:** none beyond the listed libraries (LanceDB, sentence-transformers, transformers,
  torch, google-genai, python-dotenv). The RAG-P1 and NR-P1 prompt templates are used verbatim
  from the GPT 6 Stage 3–4 report.
