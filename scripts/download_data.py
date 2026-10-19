"""Download the raw Amazon Reviews 2023 Health & Personal Care files and record their hashes.

Writes the gzip files to data/raw/ (git-ignored) and a manifest with URL, size and SHA-256
to manifests/raw_sources.json (committed), so the exact source snapshot can be verified later.
"""

import hashlib
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
MANIFEST = ROOT / "manifests" / "raw_sources.json"

BASE = "https://mcauleylab.ucsd.edu/public_datasets/data/amazon_2023/raw"
SOURCES = {
    "reviews": f"{BASE}/review_categories/Health_and_Personal_Care.jsonl.gz",
    "metadata": f"{BASE}/meta_categories/meta_Health_and_Personal_Care.jsonl.gz",
}


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def download(url: str, dest: Path) -> None:
    tmp = dest.with_suffix(dest.suffix + ".part")
    with urllib.request.urlopen(url, timeout=60) as resp, tmp.open("wb") as out:
        total = int(resp.headers.get("Content-Length", 0))
        done = 0
        while chunk := resp.read(1 << 20):
            out.write(chunk)
            done += len(chunk)
            if total:
                print(f"\r  {dest.name}: {done / total:6.1%}", end="", file=sys.stderr)
    print(file=sys.stderr)
    tmp.rename(dest)


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    entries = {}
    for name, url in SOURCES.items():
        dest = RAW_DIR / url.rsplit("/", 1)[1]
        if dest.exists():
            print(f"exists, skipping download: {dest.name}", file=sys.stderr)
        else:
            print(f"downloading {url}", file=sys.stderr)
            download(url, dest)
        entries[name] = {
            "url": url,
            "file": str(dest.relative_to(ROOT)),
            "bytes": dest.stat().st_size,
            "sha256": sha256_of(dest),
        }
    manifest = {"retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "sources": entries}
    if MANIFEST.exists():
        old = json.loads(MANIFEST.read_text())
        for name, e in entries.items():
            prev = old.get("sources", {}).get(name)
            if prev and prev["sha256"] != e["sha256"]:
                sys.exit(f"SHA-256 mismatch for {name}: manifest {prev['sha256']} vs local {e['sha256']}")
        manifest["retrieved_at"] = old.get("retrieved_at", manifest["retrieved_at"])
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
