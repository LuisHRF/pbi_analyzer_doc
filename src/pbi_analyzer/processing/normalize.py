from __future__ import annotations

from typing import List, Dict
import polars as pl

from pbi_analyzer.models.schema import (
    ColumnModel,
    ComplexityLevel,
    ModelMetadata,
    TableModel,
)

from .categorize import categorize_measure
from .dax_format import complexity_level


def normalize_columns(table: TableModel) -> None:
    for col in table.columns:
        if col.category == col.category.unknown:
            name = col.name.lower()
            if any(k in name for k in ("date", "fech", "anio", "year", "month")):
                col.category = col.category.temporal
            elif any(k in name for k in ("lat", "lon", "country", "city", "state")):
                col.category = col.category.geo
            elif col.data_type in {col.data_type.int64, col.data_type.double, col.data_type.decimal}:
                col.category = col.category.numeric
            else:
                col.category = col.category.descriptive


def normalize_measures(table: TableModel) -> None:
    for m in table.measures:
        if m.category == m.category.unknown:
            m.category = categorize_measure(m.name, m.description or "")
        if m.complexity == ComplexityLevel.unknown:
            m.complexity = complexity_level(m.expression)


def normalize_model(metadata: ModelMetadata) -> ModelMetadata:
    for table in metadata.tables:
        normalize_columns(table)
        normalize_measures(table)
    return metadata


def to_polars_frames(metadata: ModelMetadata) -> Dict[str, pl.DataFrame]:
    tables_rows: List[dict] = []
    columns_rows: List[dict] = []
    measures_rows: List[dict] = []
    rels_rows: List[dict] = []

    for t in metadata.tables:
        tables_rows.append(
            {
                "table": t.name,
                "description": t.description,
                "is_hidden": t.is_hidden,
                "semantic_id": t.semantic_id,
            }
        )
        for c in t.columns:
            columns_rows.append(
                {
                    "table": t.name,
                    "column": c.name,
                    "type": c.data_type.value,
                    "category": c.category.value,
                    "is_hidden": c.is_hidden,
                    "is_key": c.is_key,
                    "is_nullable": c.is_nullable,
                    "semantic_id": c.semantic_id,
                }
            )
        for m in t.measures:
            measures_rows.append(
                {
                    "table": t.name,
                    "measure": m.name,
                    "category": m.category.value,
                    "complexity": m.complexity.value,
                    "is_hidden": m.is_hidden,
                    "semantic_id": m.semantic_id,
                }
            )

    for r in metadata.relationships:
        rels_rows.append(
            {
                "from_table": r.from_table,
                "from_column": r.from_column,
                "to_table": r.to_table,
                "to_column": r.to_column,
                "type": r.rel_type.value,
                "cross_filter": r.cross_filter.value,
                "is_active": r.is_active,
                "semantic_id": r.semantic_id,
            }
        )

    return {
        "tables": pl.DataFrame(tables_rows) if tables_rows else pl.DataFrame(),
        "columns": pl.DataFrame(columns_rows) if columns_rows else pl.DataFrame(),
        "measures": pl.DataFrame(measures_rows) if measures_rows else pl.DataFrame(),
        "relationships": pl.DataFrame(rels_rows) if rels_rows else pl.DataFrame(),
    }
