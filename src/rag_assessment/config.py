"""Load the baseline configuration and expose its identity."""

import hashlib
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = ROOT / "configs/baseline.toml"


def load_config(path: Path = DEFAULT_CONFIG) -> dict:
    raw = path.read_bytes()
    cfg = tomllib.loads(raw.decode("utf-8"))
    cfg["_meta"] = {"path": str(path.relative_to(ROOT)), "sha256": hashlib.sha256(raw).hexdigest()}
    return cfg
