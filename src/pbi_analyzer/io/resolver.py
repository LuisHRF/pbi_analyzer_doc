from __future__ import annotations

from pathlib import Path
from typing import Iterable, List


def glob_inputs(pattern: str) -> List[Path]:
    paths = [Path(p) for p in Path().glob(pattern)]
    return [p for p in paths if p.suffix.lower() in {".pbit", ".pbix", ".json"}]


def ensure_output_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path