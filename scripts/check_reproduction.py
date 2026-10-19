"""Recompute every reported metric from the saved outputs and check that nothing changes.

Works without git (for example in the submitted ZIP): it hashes the reported score files, re-runs
the validity suite and all scoring commands, then compares the hashes. It makes no model calls and
needs no data download, because scoring falls back to evaluation/evidence_snapshot/ when data/ is
absent.

    uv run python scripts/check_reproduction.py
"""

import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = [
    "evaluation/metric_sanity_results.json",
    "analysis/development_summary.json", "analysis/development_comparison.csv", "analysis/category_breakdown.csv", "runs/per_question_scores.jsonl",
    "runs/e1_product_coherent_dev/comparison_with_B.json", "runs/e1_product_coherent_dev/per_question_scores.jsonl",
    "runs/e2_distractor_removal_dev/comparison_with_B.json", "runs/e2_distractor_removal_dev/per_question_scores.jsonl",
    "runs/final_test/final_test_summary.json", "runs/final_test/per_question_scores.jsonl",
]
COMMANDS = [
    ["scripts/run_sanity_checks.py"],
    ["-m", "rag_assessment.baseline", "score"],
    ["-m", "rag_assessment.experiments", "score", "E1"],
    ["-m", "rag_assessment.experiments", "score", "E2"],
    ["-m", "rag_assessment.final_test", "score"],
]


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    before = {f: digest(ROOT / f) for f in FILES}
    from rag_assessment.scoring import Visibility
    source = Visibility().source
    for cmd in COMMANDS:
        r = subprocess.run([sys.executable, *cmd], cwd=ROOT, capture_output=True, text=True)
        if r.returncode != 0:
            print(f"FAIL {' '.join(cmd)}\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}")
            sys.exit(1)
    after = {f: digest(ROOT / f) for f in FILES}
    changed = [f for f in FILES if before[f] != after[f]]
    for f in FILES:
        print(("SAME    " if f not in changed else "CHANGED ") + f)
    print(f"evidence source: {source}; {len(FILES) - len(changed)}/{len(FILES)} files identical after recomputation")
    sys.exit(1 if changed else 0)


if __name__ == "__main__":
    main()
