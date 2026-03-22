from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any


WORD_RE = re.compile(r"\w+")


def slugify(value: str) -> str:
    lowered = re.sub(r"[^a-zA-Z0-9]+", "_", value.strip().lower())
    return lowered.strip("_") or "unknown"


def estimate_tokens(text: str) -> int:
    return max(1, math.ceil(len(WORD_RE.findall(text)) * 1.3))


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def stable_score(*parts: str) -> float:
    raw = "::".join(parts).encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()[:8]
    return int(digest, 16) / 0xFFFFFFFF


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def write_json(path: Path, payload: Any) -> None:
    ensure_dir(path.parent)
    path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))

