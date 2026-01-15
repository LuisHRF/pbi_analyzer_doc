from __future__ import annotations

from pathlib import Path
from typing import List

import orjson

from pbi_analyzer.models.schema import ModelMetadata
from pbi_analyzer.models.context import build_context_lines


def export_jsonl(metadata: ModelMetadata, output_path: Path) -> Path:
    lines = build_context_lines(metadata)
    
    with output_path.open("wb") as f:
        for line in lines:
            f.write(orjson.dumps(line))
            f.write(b"\n")
    
    return output_path


def export_jsonl_string(metadata: ModelMetadata) -> str:
    lines = build_context_lines(metadata)
    output = []
    for line in lines:
        output.append(orjson.dumps(line).decode("utf-8"))
    return "\n".join(output)


def get_context_lines(metadata: ModelMetadata) -> List[dict]:
    return build_context_lines(metadata)
