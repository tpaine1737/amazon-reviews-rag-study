"""Draw the fixed language/structure audit sample: 50 reviews + 20 metadata records.

Records are ordered by sha256("lang-audit-v1" LF source_id) and the first 50 / 20 are taken, so
the sample is independent of file order and reproducible. Prints the exposure view for manual
review; labels are stored separately in audits/language_audit.json (no review text committed).

Run: uv run python scripts/language_audit_sample.py
"""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAMESPACE = "lang-audit-v1"


def sample(path: Path, k: int) -> list[dict]:
    recs = [json.loads(line) for line in path.open(encoding="utf-8")]
    key = lambda r: hashlib.sha256(f"{NAMESPACE}\n{r['source_id']}".encode()).hexdigest()
    return sorted(recs, key=key)[:k]


def main() -> None:
    for r in sample(ROOT / "data/corpus/reviews.jsonl", 50):
        e = r["exposure"]
        print(f"[{r['source_id']}] {e['title']} || {e['text'][:300]}".replace("\n", " / "))
    print("=" * 80)
    for m in sample(ROOT / "data/corpus/metadata.jsonl", 20):
        e = m["exposure"]
        feats = " ; ".join(e.get("features", []))[:150]
        desc = " ; ".join(e.get("description", []))[:150]
        print(f"[{m['source_id']}] {e.get('title', '')[:120]} || features: {feats} || desc: {desc}".replace("\n", " / "))


if __name__ == "__main__":
    main()
