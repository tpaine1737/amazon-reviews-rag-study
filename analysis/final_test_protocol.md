# Final test protocol (registered 2026-10-19T16:49Z, before any test question was retrieved or answered)

The approach is fixed after Experiment 2. The 20 test questions of eval-v1
(`evaluation/questions_test.jsonl`, hashed in `evaluation/evaluation_manifest.json`) are run once.
Nothing is tuned afterwards. Until now only counts and question IDs of the test set have been
read: 16 answerable, 1 partial, 3 insufficient. No test question text, gold, retrieval or output
was opened.

## Conditions

| Condition | Configuration | Role |
|---|---|---|
| B | `configs/baseline.toml` (distance top-5) | Dense RAG baseline |
| NR | `configs/baseline.toml`, NR-P1, no retrieval | No-retrieval baseline |
| **E1** | `configs/e1_product_coherent.toml` (product-coherent selection) | **Selected approach (user decision)** |
| E2 | `configs/e2_distractor_removal.toml` (distractor removal, no-op clause) | Applicable variant from Experiment 2 |

All four share the generator (gemini-3.5-flash-lite, generateContent, thinking LOW, 2,048 output
tokens, no sampling parameters), the frozen index, k = 5, the 10 recorded candidates and the
packing (`pack-v1.1`).

## Run order and records

1. Gates: the frozen evaluation manifest and the passing sanity suite.
2. Retrieval and packets for all 20 questions under B, E1 and E2, before any generation call.
3. B and NR in balanced question pairs, using the Stage 7 pair-order rule on the test questions.
   Then E1, then E2 (RAG-P1), in the same question order.
4. A request identical to one already sent (same prompt, packet text and decoding) is answered
   from the exact-match cache and recorded as reused.
5. First completed response only; at most one transient retry per request from the global reserve;
   no quality retries.
6. Records per condition: retrieval traces, the selection (anchor, original and selected ranks),
   exact packets, responses with all attempts, and a run manifest holding config and code hashes.

At most 80 generation requests; fewer when packets coincide.

## Judgements and second review

- Claude's first pass follows `judgment-rubric-v1`. Correctness is judged from a condition-masked
  view and grounding from a packet view.
- An E1 or E2 row whose packet and response text equal B's is copied from B's judgement.
- **The user's second review** (same triggers as dev, user decision):
  - every row with E = 1 or U = 1;
  - all conditions of the partial and insufficient questions: q-35934e1a, q-4ee1240d, q-af01b663,
    q-d703474d;
  - a control sample of one question per category, all conditions. It is chosen by the lowest
    SHA-256 of `["stage9-test-second-review-control-v1", 42, question_id]`, computed from IDs only:
    metadata q-51dd586a, single review q-a144e6be, review+metadata q-5f18edc9, multi-review
    q-23206fb3, evidence limits q-35934e1a;
  - every E1 or E2 row that differs from B.
- Disagreements are resolved against the sources. Old and new labels are kept.

## Reported results (no p-values or confidence intervals; metric spec `stage6-metric-spec-v1`)

- Per condition: A, H@5, C, D, G, V/CC/CP, CAR, FA-corpus, FA-context, UAR, and status counts.
  For each RAG condition, H@5 is computed on its own pre-pack selection.
- Paired: E1 − B (primary), E2 − B, B − NR and E1 − NR. For each: mean Δ, win/tie/loss, every
  regression ID and the leave-one-out range.
- Category breakdown; wrong-identity answer counts; the manipulation check (anchor correct or
  wrong, per question).
- All failures and regressions, and three concrete cases.

## What the test can and cannot show

- E1's dev gain came from 1–2 questions. On 20 unseen questions it may not repeat.
- A wrong anchor can drop the asked product's evidence. This is reported as E1's own regression,
  not excluded.
- Test results are not used to change any component, judgement rule or gold. A defect found in a
  test question is reported, with the unchanged score kept alongside.
