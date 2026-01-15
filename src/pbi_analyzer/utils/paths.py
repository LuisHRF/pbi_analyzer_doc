from __future__ import annotations

import re
from pathlib import Path

_slug_re = re.compile(r"[^a-zA-Z0-9._-]+")

def slugify(text: str) -> str:
    slug = _slug_re.sub("-", text).strip()
    return slug or "unnamed"

def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path

def build_output_path(base: Path, source_name: str) -> Path:
    safe = slugify(source_name)
    out = base / safe
    out.mkdir(parents=True, exist_ok=True)
    return out