from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

import orjson

from pbi_analyzer.models.schema import ModelMetadata


def metadata_to_dict(metadata: ModelMetadata) -> Dict[str, Any]:
    return {
        "model_name": metadata.model_name,
        "generated_at": metadata.generated_at.isoformat(),
        "locale": metadata.locale,
        "source_path": metadata.source_path,
        "version": metadata.version,
        "summary": {
            "tables": metadata.table_count,
            "columns": metadata.column_count,
            "measures": metadata.measure_count,
            "relationships": metadata.relationship_count,
        },
        "tables": [
            {
                "name": t.name,
                "description": t.description,
                "is_hidden": t.is_hidden,
                "semantic_id": t.semantic_id,
                "columns": [
                    {
                        "name": c.name,
                        "data_type": c.data_type.value,
                        "category": c.category.value,
                        "description": c.description,
                        "format_string": c.format_string,
                        "is_hidden": c.is_hidden,
                        "is_key": c.is_key,
                        "is_nullable": c.is_nullable,
                        "display_folder": c.display_folder,
                        "semantic_id": c.semantic_id,
                    }
                    for c in t.columns
                ],
                "measures": [
                    {
                        "name": m.name,
                        "expression": m.expression,
                        "description": m.description,
                        "format_string": m.format_string,
                        "display_folder": m.display_folder,
                        "category": m.category.value,
                        "complexity": m.complexity.value,
                        "is_hidden": m.is_hidden,
                        "semantic_id": m.semantic_id,
                    }
                    for m in t.measures
                ],
            }
            for t in metadata.tables
        ],
        "relationships": [
            {
                "from_table": r.from_table,
                "from_column": r.from_column,
                "to_table": r.to_table,
                "to_column": r.to_column,
                "rel_type": r.rel_type.value,
                "cross_filter": r.cross_filter.value,
                "is_active": r.is_active,
                "semantic_id": r.semantic_id,
            }
            for r in metadata.relationships
        ],
    }


def export_json(metadata: ModelMetadata, output_path: Path) -> Path:
    data = metadata_to_dict(metadata)
    json_bytes = orjson.dumps(data, option=orjson.OPT_INDENT_2)
    output_path.write_bytes(json_bytes)
    return output_path


def export_json_string(metadata: ModelMetadata) -> str:
    data = metadata_to_dict(metadata)
    return orjson.dumps(data, option=orjson.OPT_INDENT_2).decode("utf-8")
