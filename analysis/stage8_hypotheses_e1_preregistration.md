# Stage 8 — Observed weakness, four hypotheses and Experiment 1 pre-registration

Registered 2026-10-19, before any intervention code, changed context or variant output existed.
Basis: the frozen dev baseline (commit `fe7d8b2`) and the Stage 8 research report
([docs/stage8-hypothesis-research-report-tr.md](../docs/stage8-hypothesis-research-report-tr.md), GPT 6).
That report had no access to dev results. Its H1–H4 are written for a hypothetical symptom S*,
and its own rule is to diagnose the real traces first, drop any class the traces exclude, and write
real alternatives in its place. This file does that. Test questions, gold, outputs and scores
were not opened.

## Frozen baseline B (inputs to every comparison)

| Artefact | SHA-256 |
|---|---|
| `evaluation/evaluation_manifest.json` (eval-v1) | `c0776ad9d9fd14946f2185828e15ee358e8cf2c18b267bbb95665183709eba02` |
| `configs/baseline.toml` | `6f1be81144821779bfbaf3cfb08534ad019cc90b639308cc94cba04b0b26d9cd` |
| `runs/baseline_rag_dev/run_manifest.json` (`dev-baseline-20261019T144052Z`) | `6deda96f1318b90537c091fa8968f36d417311633645c2fd8ab9ddad31351871` |
| `runs/baseline_rag_dev/retrieval.jsonl` | `8d6efa4ab36fe309821c9a78285193893a734bfc864eb83d59bbb218ea353683` |
| `runs/baseline_rag_dev/contexts.jsonl` | `fdcbfc5247a151319b1f82c88b5a4d688f21df1c6922f91e3c3e6f99088e4ec0` |
| `runs/baseline_rag_dev/responses.jsonl` | `c74876cad01ede1438bcdc13b291acc5c21cdd9bcf3b29b01e3371807eb85240` |
| `runs/judgments.jsonl` (first pass + user second review) | `b6d898ce2094938efeefb9ec679b399f4e7982c2159e670d9d4ec9c7415bb888` |

The Stage 8 report's "baseline to keep" table lists an older stack (gemini-3.8-flash, the
Interactions API, long source IDs). The real B is the one above (gemini-3.5-flash-lite,
generateContent, short IDs). As the report itself requires, B is not rebuilt to match the report.

## Read-only diagnosis (recorded traces only, no new retrieval or model calls)

Final dev scores, RAG vs no-retrieval: A 0.85 vs 0.15. The 1.5 A points RAG loses all come from
three questions:

| Question | Category | A | First stage where the asked product's evidence is lost |
|---|---|---:|---|
| q-719acc65 | review_plus_metadata (the report's S* case) | 0.5 | **Representation.** The required listing field (`details.Product Benefits`) is in metadata chunk `m-B0C9FZ39BL:c01`. That chunk's encoder text carries no product title; the title is only in `c00`. It is not among the 10 recorded candidates. |
| q-74fe36fc | multi_review_synthesis | 0.5 | **Selection.** The second required review `r401548` is at rank 8. Ranks 1 and 4 are reviews of a different Hitachi Hada Crie model (B00CN086P6), and they take its place in the top 5. **Generation:** the answer attributes the rank-1 review to the asked product (E = 1, wrong identity). |
| q-966ed90a | multi_review_synthesis | 0.5 | **Generation.** The packet holds the full registered set (D = 1). The rank-5 chunk, a review of another konjac sponge set (B086Z1X3VR), is still attributed to the asked product (E = 1, wrong identity). |

Corpus-wide, 2,524 of the 14,316 metadata chunks have no product title in their encoder text.

**What the traces rule out from the report's H1–H4:**
- **H1 as written:** its rule anchors on the rank-1 review. In q-74fe that review belongs to the
  wrong product, and in q-719 the required metadata chunk is not in the pool. Ruled out.
- **H3 (packing loss):** H@5 equals D on every dev question, so no evidence is lost in packing.
  Ruled out.
- **H4 (sufficient packet, missing fact):** every dev question with D = 1 has C_fact = 1. Ruled out
  for fact coverage.
- **H2 (title-less metadata chunk):** its precondition is confirmed in q-719.

**Counterexamples:**
- All 10 baseline packets contain sources from other products, and 8 answers do not misuse them.
- 7 of 9 positive-gold questions have H@5 = 1.
- The other review+metadata question (q-87c81127) succeeds: its listing field is in the titled
  `c00` chunk.

**Validity note (user decision: labels unchanged, recorded as a limitation).** The q-74fe question
names "the Hitachi HADA CRIE facial moisturizer massager". That wording also fits the CM-N2000-W
"Hada Crie Cool" model. The gold product is defined (B0050X3FEA). The answer mixes reviews of two
different models without telling them apart, so the wrong-identity label stands.

## Observed weakness (selected by the user)

**W — Product identity is lost across the pipeline.** Evidence is not tied to the asked product:
- it is not represented with the product's identity (q-719);
- it is crowded out of the top 5 by near-identical products (q-74fe);
- evidence about a different product is attributed to the asked one (q-966, q-74fe).

Operational definition: a usable RAG answer to a single-product question loses A or G because of
evidence that belongs to, or is not linked to, the asked `parent_asin`.

Support: 3 of 10 dev questions, covering all 1.5 of RAG's lost A points. Counterexamples: listed
above.

## Four hypotheses

| | H1 — representation | H2 — selection | H3 — presentation | H4 — instruction |
|---|---|---|---|---|
| Mechanism | Metadata continuation chunks are embedded without the product title, so product-specific queries do not reach them. | Exact top-5 selection by distance is product-incoherent. Chunks of near-identical products outrank or displace the asked product's evidence and enter the packet as distractors. | A review's product is shown only as a `parent_asin` in its header, plus a separate title-only block. The model links reviews to the wrong product. | The prompt never asks the model to check that a source is about the asked product before using it. |
| Observed support | q-719: the gold chunk has no title and is outside the top 10. | q-74fe: gold at rank 8 behind two other-product reviews. q-966: an other-product review at rank 5. | q-966 and q-74fe: both misattributed sources carry another `parent_asin` and a different title block. | The same two misattributions; RAG-P1 has no identity-check sentence. |
| Counter-evidence | 2,524 such chunks exist, but only one dev failure shows this route. | 8 of 10 answers ignore the other-product sources in their packets. | 8 answers keep products apart under the same format. | The same 8 answers. |
| Literature | Conti et al., EMNLP 2025 (context outside the chunk); Chen et al., EMNLP 2024 (retrieval unit) | Yun & Kim 2026, arXiv:2609.07050 (complementary-evidence coverage); Xiong et al. 2021 (multi-source dense retrieval) | Hagström et al., ACL 2025 (context utilisation with real distractors); Joren et al., ICLR 2025 (context sufficiency vs use) | Joren et al., ICLR 2025; Wallat et al., ICTIR 2025 (correct citation ≠ faithful use); Liu et al., TACL 2024 (position, as a rival) |
| Minimal test | Add the canonical title (≤ 64 BGE tokens) to the **embedding view** of the 2,524 title-less metadata chunks; the displayed text stays the same. | Gold-free product-coherent selector over the same 10 candidates (rule below). | Insert the product title into each review block's displayed header. Members and order unchanged. | One sentence in RAG-P1; same packets. |
| Primary endpoint | Paired ΔH@5 | Paired ΔH@5, plus the count of answers with a wrong-identity claim | Count of wrong-identity claims | Count of wrong-identity claims |
| Strongest rival | Extra tokens or query–title overlap, not identity | Different packet length, composition or position, not product coherence | General salience of the header | Prompt length or instruction salience |
| Cost | Re-embed 2,524 chunks and build a new index view; 10 calls | No re-embedding; 10 calls | 10 calls | 10 calls |
| Status | Deferred | **Selected for E1** | Deferred | Deferred |

**Selection rubric** (Stage 8 report: E/T/X/F/R = 30/25/20/15/10, each scored 0–4, every criterion
≥ 2). Claude's scores:

| | E | T | X | F | R | Score |
|---|---|---|---|---|---|---|
| H1 | 2 | 3 | 3 | 2 | 3 | 63.75 |
| H2 | 3 | 2 | 3 | 3 | 4 | 71.25 |
| H3 | 2 | 3 | 2 | 3 | 3 | 62.5 |
| H4 | 2 | 3 | 3 | 4 | 2 | 68.75 |

H2 is selected (user decision). It is the only hypothesis whose traces cover both the retrieval
and the generation side of W, and it needs no re-embedding.

Deferred, with reasons:
- **H1:** a single dev case (q-719), and E1 cannot move it because the gold chunk is outside the
  candidate pool.
- **H3 and H4:** they test only the generation side, and the same format and prompt work in
  8 of 10 answers.

All three stay in the log and the final discussion.

## Experiment 1 pre-registration (H2, single factor: the top-5 selection rule)

**Variant `E1` = baseline with selection rule `select-v2-product-coherent`.**

Selection rule:
1. Input: the same 10 candidates, in the same order, from the same frozen index and query.
2. The anchor product is the `parent_asin` with the most chunks among those 10. Ties go to the
   product whose best chunk ranks highest.
3. Fill the 5 slots with anchor-product chunks in rank order. If the anchor has fewer than 5,
   fill the remaining slots with the other candidates in rank order.
4. Selected groups keep their original relative rank order.

**Unchanged:**
- Packing `pack-v1.1`: whole-group drop from the bottom, identity segments, S-labels in packet
  order, a 3,000 evidence-token budget and a 4,096 input budget.
- Prompt RAG-P1, gemini-3.5-flash-lite with decoding as in B, 10 candidates, k = 5.

The rule uses no gold, category or question type. It assumes single-product questions, which holds
for every eval-v1 question; a comparison question would be harmed, and this is a stated limitation.

**Analysis sets:** all 10 dev questions; the 9 positive-gold questions for H@5 and D. No question
is added or removed after results.

**Endpoints:**
- Primary mechanism: paired ΔH@5 over the 9 positive-gold questions.
- Co-primary identity: the number of RAG answers with a `wrong_identity` extra claim (B: 2 of 10).
- Secondary: D, C_fact, A (paired d_q, win/tie/loss, every regression ID, leave-one-out range),
  G, V/CC/CP, FA-corpus, FA-context, UAR, CAR, category A.

**Predictions** (B → E1):
- **q-74fe36fc:** the anchor is B0050X3FEA (5 of the top 10). `r401548` (rank 8) enters and the two
  B00CN086P6 reviews leave. H@5 and D go 0 → 1. The wrong-identity claim disappears. C_fact rises
  if the answer uses F2.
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

**Regression triggers** (Stage 8 report §9.2, fixed now):
- mean ΔA < 0 over all 10 dev questions;
- ΔG < 0 on the commonly scored questions;
- any new material E or U on a paired question.

Any of these makes the branch `degrades`. If the mechanism endpoint still rises, the branch is also
tagged `mixed_gain_with_regression`.

**Controls and records:**
- The intended diff is the selection function only.
- The new run records: the anchor, the original and the selected rank of every chunk, the actual
  packet, input tokens, requested and returned model, and all attempts.
- First completed response only, with no quality retries.
- Judgements use the same rubric. Claude does the first pass from the condition-masked view; the
  user second-reviews under the same triggers as B.

**Budget:** E1 = 10 generation calls (RAG only; NR is unchanged). The free-tier limit is 15 RPM /
500 RPD; 30 calls have been used so far.

## Experiment 2 rule (registered now; branch prediction after E1, before E2)

One E2, chosen from the E1 branch, with its directional prediction written before any E2 code or
output:
- **Improves:** E2 tests the strongest rival, namely whether the gain comes from adding the asked
  product's evidence or from removing distractors. Plan: keep B's top 5, drop non-anchor chunks,
  and do not backfill.
- **Unchanged or degrades:** E2 targets the concrete rival path seen in the E1 traces.

E1 and an E2 of this kind are gold-free system variants. If the approach is fixed after E2, they
enter the final test with B and NR. A gold-using diagnostic would not enter the final test.

## Time and AI-use record (user decision)

- **Wall clock:** the repository was initialised at 2026-10-19 08:19 +03 (05:19 UTC). This
  registration was written at about 19:30 +03, roughly 11 hours later.
- No separate effort ledger was kept. The work was AI-assisted throughout: Claude for code,
  judgements and drafts; GPT 6 for the stage research reports; Codex as an aid in the user's
  reviews. The 8-hour budget is therefore not claimed to be met.
- Remaining plan, minimum: E1, E2, final test on 20 questions (B, NR, E1, and E2 if applicable),
  judgements with the user's second review, and the report.

## Experiment 2 registration (written after E1 results, before any E2 code or output)

Registered 2026-10-19T16:34Z. E1 artefacts seen at this point (SHA-256):
- `responses.jsonl`: `85c82807…`
- `contexts.jsonl`: `6e935d37…`
- first-pass `judgments.jsonl`: `665deebe…`

The user's second review of the 3 changed E1 rows is still pending.

**E1 branch: improves.** H@5 +1/9, wrong-identity answers 2 → 0, A +0.10 with no losses, no
regression trigger.

**Strongest rival to H2's account of the gain:** removing other-product distractors alone would
produce the identity gain. Pulling the anchor product's lower-ranked evidence into the packet
would then add nothing for identity. E1 changed both at once in q-74fe36fc and q-966ed90a.

**Variant `E2` = B with selection rule `select-v3-distractor-removal` (user decision).**

Rule:
1. Start from B's selection, the 5 nearest of the same 10 candidates.
2. Compute the anchor product exactly as in E1.
3. If at least one of B's 5 belongs to the anchor, drop the chunks of other products and do not
   backfill, so the packet may hold fewer than 5 groups.
4. If none of B's 5 belongs to the anchor, the rule does not apply and the selection stays B's
   (no-op).

The no-op clause exists because without it an anchor error would empty the packet. That would test
"no evidence", not distractor removal. It was added knowing q-a2096f94 is such a case.

Everything else is identical to B and E1: packing, prompt, model, decoding and budgets. The
variant is gold-free and production-applicable, so it enters the final test with B, NR and E1.
This status is fixed now, before E2 output.

**Directional predictions** (E2 compared with B and E1):

| Question | Expected E2 packet | Prediction |
|---|---|---|
| q-74fe36fc | B's 3 anchor reviews (the 2 other-model reviews dropped, `r401548` not added) | The wrong-identity claim disappears. H@5 stays 0 and F2 stays missing, so A = 0.5 (= B, < E1). |
| q-966ed90a | B's 4 anchor chunks (`r212866` dropped) | The wrong-identity claim disappears. H@5 = 1, A = 1 (= E1). |
| q-a2096f94 | No-op (the anchor has no chunk in B's top 5) | Identical to B, reused from cache. A = 1. |
| q-719acc65 | B's 4 anchor chunks | H@5 = 0, A = 0.5 (unchanged). |
| q-2bf2857e, q-588c8a6a, q-669d4b41, q-87c81127, q-8c5ddc2d, q-ca3347cc | Anchor chunks only (2–4 groups) | A, H@5 and D unchanged from B; no new E or U. |

Overall: wrong-identity answers 0, mean ΔA (E2 − B) = +0.05, and ΔA (E1 − E2) = +0.5 on
q-74fe36fc only.

**Reading the result:**
- **Supports the two-part account:** both misattributions vanish in E2 and q-74fe stays at 0.5.
  Identity comes from distractor removal; coverage comes from the anchor's added evidence.
- **Weakens the distractor explanation:** a wrong-identity claim persists in q-966ed90a or
  q-74fe36fc with no other-product source in the packet.
- **Cost of smaller context:** A or G drops on a question where only distractors were removed.
  This is reported as a regression of E2 and is not netted against gains.

**Endpoints:**
- Primary: the count of wrong-identity answers (B 2, E1 0).
- Secondary: per-question paired A, H@5, D, C_fact and G against B and against E1; new E/U;
  behaviour rates.
- The same regression triggers as E1. Judgements as for E1: rows identical to B are copied, and
  changed rows get a first pass by Claude and a second review by the user.

**Budget:** up to 10 RAG calls; 9 packets are expected to change.

## E1 final result after the user's second review (recorded after the E2 registration above)

The user's second review of the 3 changed rows: 2 agreed, 1 disputed. In q-966ed90a the dropped
"first time" qualifier of the 3-minute soak is a scope error. Claude checked it against the source
and accepted it: E 0 → 1, A 1 → 0.5, G unchanged at 5/6.

**Final E1 vs B:**

| | B | E1 |
|---|---|---|
| H@5 | 0.78 | 0.89 (+1/9) |
| D | 0.78 | 0.89 |
| A | 0.85 | 0.90 (paired +0.05: 1 win / 9 ties / 0 losses; leave-one-out [0.00, 0.06]) |
| G | 0.93 | 0.98 |
| Wrong-identity answers | 2 | 0 |

**Regression triggers applied as registered:**
- Mean ΔA < 0: no.
- ΔG < 0: no.
- A new material E or U on a paired question: **yes, read literally.** q-966ed90a's new sample
  contains a new material error claim (the scope error). Its row-level E indicator was already 1 in
  B (the wrong-identity claim), which E1 removed.

**Branch: `degrades`, tagged `mixed_gain_with_regression`.** The mechanism endpoints rose: H@5
+1/9 and wrong-identity answers 2 → 0. The E2 registration above was written on the first-pass
"improves" reading, before this second-review label existed. The branch change and the E2 decision
that follows are recorded here rather than by editing the earlier text.

Post-hoc observation, not a registered prediction: the 3-minute sentence appears in the same S5
excerpt in the B and E1 packets. B's sample did not use it; E1's new sample did.

**E2 decision after the branch change (user):** keep the registered E2 (distractor removal with
the no-op clause) unchanged. It still tests the main rival of the mechanism. Its new samples also
show whether fresh generations introduce new errors. The order of events is kept as it happened:
E2 registration, then the E1 second review, then the branch label change, then this decision.

**E2 after the user's second review:** all 9 changed rows agreed. The note on q-966ed90a reads
"Reviewers report" as a summary line with no prevalence claim, so E = 0 and g = 1 stay. The user
reported working partly in the Codex browser; this is recorded on the rows. Final E2 equals the
first pass: A 0.90 (paired +0.05 vs B), H@5 0.78, G 1.00, CC 0.67, CP 1.00, wrong-identity answers 0.
No registered regression trigger fires. The E2 predictions held.

