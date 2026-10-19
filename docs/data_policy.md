# Data Policy (corpus-policy-v1)

Readable version of the rules implemented in `src/rag_assessment/corpus.py` and
`src/rag_assessment/text.py`. The frozen result is identified by the corpus fingerprint in
[`manifests/corpus_manifest.json`](../manifests/corpus_manifest.json).

## Sources

Amazon Reviews 2023, category `Health_and_Personal_Care` (McAuley Lab, UC San Diego; Hou et al.,
2024), raw files only:

- `review_categories/Health_and_Personal_Care.jsonl.gz`
- `meta_categories/meta_Health_and_Personal_Care.jsonl.gz`

URLs, archive SHA-256 and sizes are in [`manifests/raw_sources.json`](../manifests/raw_sources.json);
decompressed-stream SHA-256 and physical line counts are in the corpus manifest. A rebuild must
match these digests. No Hugging Face loader or recommendation split is used, because the loader
transforms fields and can skip rows.

The dataset authors state they cannot assign a licence to the data, so the raw files and the
canonical corpus are not committed. The repository holds code, manifests and ID lists; the corpus is
rebuilt from the checksum-verified sources.

## Eligibility (per raw review line)

1. Terminal LF/CRLF removed; blank lines are counted but are not records.
2. Strict UTF-8 decoding and strict JSON: duplicate keys or `NaN`/`Infinity` are parse failures.
3. The value must be a JSON object.
4. `parent_asin` must be a non-empty string without whitespace or control characters.
5. The norm-v1 title or text must be non-empty. Title-only reviews are kept.

No minimum length, rating, date, helpfulness, verified-purchase or language filter. Every exclusion is
written to `manifests/exclusions.jsonl` with one terminal reason (none occurred in corpus-v1).

## Exact duplicates

Two lines are duplicates only if their bytes (minus the terminal newline) are identical. The line with
the smallest physical number is retained; the others are aliases in
`manifests/duplicate_aliases.jsonl`, and every alias is re-read and byte-compared with its retained
line during the build. Same text from different users or times is not a duplicate.

## Sampling

- Unit: review. Universe: all eligible, unique lines of the full file.
- `raw_fingerprint = sha256(line bytes)`;
  `priority = sha256("aimultiple-stage2-review-sampling-v1\nHealth_and_Personal_Care\n42\n" + raw_fingerprint + "\n")`.
- Ascending priority (ties by fingerprint): the first 25,000 are the corpus, the next 5,000 the
  ordered reserve (`manifests/reserve_review_ids.txt`). Reserve reviews are not in the corpus; a
  promotion would create a new corpus version.
- No per-product cap and no quotas; heavily reviewed products are represented in proportion to their
  reviews.

## Metadata

Left lookup `review.parent_asin = metadata.parent_asin` over the full metadata file. Each review
carries `metadata_source_ids` (empty if unmatched) and `metadata_match_status`. Several distinct
metadata rows for one parent would be a hard failure until a conflict rule is defined; identical rows
would be aliases. Metadata is never borrowed from another product and `store` is never used as brand.

## Canonical records

`data/corpus/reviews.jsonl` and `data/corpus/metadata.jsonl`, one JSON object per line, ordered by
physical line. Each record has:

| Field | Content |
|---|---|
| `source_id` | `r{1-based line:06d}` or `m-{parent_asin}` (generated, not an Amazon ID) |
| `locator` | source file, 1-based physical line, decompressed-stream SHA-256 |
| `raw_fingerprint`, `duplicate_lines` | dedup identity and alias lines |
| `raw` | the parsed raw object, unchanged |
| `normalized` | norm-v1 view of text fields |
| `normalization_steps` | which norm-v1 steps changed each field |
| `exposure` | exposure-v1 view (what may be embedded or sent to the hosted model) and its masks |
| `field_status` | absent / null / empty / invalid / valid (or present) per field |
| `typed` | validated typed values (rating, review date, helpful votes, price at crawl, brand from `details`) |
| `metadata_source_ids` | review → metadata links |

Serialization: UTF-8, LF, keys sorted recursively, separators `(",", ":")`, `ensure_ascii=False`,
`allow_nan=False`. Generated answers, questions, gold answers and scores never enter these files.

## norm-v1 (derived view; raw text is never modified)

1. HTML entities unescaped once.
2. `<br>`, `<p>`, `<div>` tags → newline; inline `<span>`, `<a>`, `<b>`, `<i>`, `<u>`, `<em>`,
   `<strong>` tags removed. Other `<`/`>` text (e.g. "< 5 mg") is untouched.
3. Unicode NFC (not NFKC).
4. CR/CRLF → LF; C0 control characters except tab/newline removed.
5. Runs of spaces/tabs collapsed per line, lines trimmed, 3+ blank lines reduced to one blank line.

Negation, numbers, units, punctuation and names are not changed; no stemming, translation or LLM
rewriting.

## exposure-v1 (hosted view)

On top of norm-v1: URLs, e-mail addresses and North-American-style phone numbers are replaced with
`[URL]`, `[EMAIL]`, `[PHONE]` (trailing sentence punctuation stays). `user_id` and media links are
never part of the exposure view. Masks are recorded with field and span. The Gemini Free Tier uses
submitted content to improve Google products, which is why this view exists; the regexes are not a
complete anonymisation and the limitation is reported.

## Freeze and change control

The corpus is frozen only when all hard gates pass (archive digests, stream stability between passes,
byte-identical aliases, record accounting, ≥25,000 reviews, no row duplication, no ID collisions,
all metadata links resolve to the same parent, no unresolved metadata conflicts). The corpus
fingerprint is the SHA-256 of the manifest's static `content_contract` (file digests, source
identities, policies, counts, gates); build time and paths live in `manifests/build_record.json`.

Any change to sources, eligibility, dedup, sampling, normalization, exposure or links creates a new
corpus version; all compared runs must then be redone on it. Changing chunking or retrieval
representations does not change the corpus.
