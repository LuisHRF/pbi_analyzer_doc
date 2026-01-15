from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, List, Dict
from zipfile import ZipFile

from pbi_analyzer.models.schema import (
    ColumnModel,
    ComplexityLevel,
    CrossFilterDirection,
    DataCategory,
    DataType,
    MeasureCategory,
    MeasureModel,
    ModelMetadata,
    RelationshipModel,
    RelationshipType,
    TableModel,
)
from .decoder import decode_text, load_schema_json


class DataModelExtractionError(Exception):
    pass


DATA_MODEL_FILENAME = "DataModelSchema"


def _datatype_from_source(value: str | None) -> DataType:
    if not value:
        return DataType.unknown
    mapping = {
        "string": DataType.string,
        "int64": DataType.int64,
        "double": DataType.double,
        "decimal": DataType.decimal,
        "boolean": DataType.boolean,
        "date": DataType.date,
        "dateTime": DataType.datetime,
    }
    return mapping.get(value, DataType.unknown)


def _category_from_source(value: str | None) -> DataCategory:
    if not value:
        return DataCategory.unknown
    lowered = value.lower()
    if "time" in lowered or "date" in lowered:
        return DataCategory.temporal
    if "geo" in lowered or "country" in lowered or "city" in lowered:
        return DataCategory.geo
    return DataCategory.unknown


def _relationship_type(value: str | None) -> RelationshipType:
    mapping = {
        "manyToOne": RelationshipType.many_to_one,
        "oneToOne": RelationshipType.one_to_one,
        "oneToMany": RelationshipType.one_to_many,
        "manyToMany": RelationshipType.many_to_many,
    }
    return mapping.get(value or "", RelationshipType.unknown)


def _cross_filter(value: str | None) -> CrossFilterDirection:
    mapping = {
        "oneDirection": CrossFilterDirection.single,
        "bothDirections": CrossFilterDirection.both,
    }
    return mapping.get((value or "").lower(), CrossFilterDirection.unknown)


def _parse_columns(raw_cols: List[Dict[str, Any]]) -> List[ColumnModel]:
    cols: List[ColumnModel] = []
    for c in raw_cols or []:
        cols.append(
            ColumnModel(
                name=c.get("name") or c.get("sourceColumn") or "unknown",
                data_type=_datatype_from_source(c.get("dataType")),
                category=_category_from_source(c.get("dataCategory")),
                description=c.get("description"),
                format_string=c.get("formatString"),
                is_hidden=bool(c.get("isHidden", False)),
                is_key=bool(c.get("isKey", False)),
                is_nullable=bool(c.get("isNullable", True)),
                display_folder=c.get("displayFolder"),
            )
        )
    return cols


def _normalize_expression(expr: Any) -> str:
    if expr is None:
        return ""
    if isinstance(expr, str):
        return expr
    if isinstance(expr, list):
        return "\n".join(str(line) for line in expr)
    return str(expr)


def _parse_measures(raw_measures: List[Dict[str, Any]]) -> List[MeasureModel]:
    measures: List[MeasureModel] = []
    for m in raw_measures or []:
        measures.append(
            MeasureModel(
                name=m.get("name", "unknown"),
                expression=_normalize_expression(m.get("expression")),
                description=m.get("description"),
                format_string=m.get("formatString"),
                display_folder=m.get("displayFolder"),
                category=MeasureCategory.unknown,
                complexity=ComplexityLevel.unknown,
                is_hidden=bool(m.get("isHidden", False)),
            )
        )
    return measures


def _parse_tables(raw_tables: List[Dict[str, Any]]) -> List[TableModel]:
    tables: List[TableModel] = []
    for t in raw_tables or []:
        tables.append(
            TableModel(
                name=t.get("name", "unknown"),
                description=t.get("description"),
                is_hidden=bool(t.get("isHidden", False)),
                columns=_parse_columns(t.get("columns", [])),
                measures=_parse_measures(t.get("measures", [])),
            )
        )
    return tables


def _parse_relationships(raw_rels: List[Dict[str, Any]]) -> List[RelationshipModel]:
    rels: List[RelationshipModel] = []
    for r in raw_rels or []:
        rels.append(
            RelationshipModel(
                from_table=r.get("fromTable", "unknown"),
                from_column=r.get("fromColumn", "unknown"),
                to_table=r.get("toTable", "unknown"),
                to_column=r.get("toColumn", "unknown"),
                rel_type=_relationship_type(r.get("relationshipType")),
                cross_filter=_cross_filter(r.get("crossFilteringBehavior")),
                is_active=bool(r.get("isActive", True)),
            )
        )
    return rels


def _find_schema_member(zip_file: ZipFile) -> str:
    for name in zip_file.namelist():
        if name.endswith(DATA_MODEL_FILENAME):
            return name
    raise DataModelExtractionError("DataModelSchema no encontrado en el .pbit")


def load_model_metadata(path: Path, locale: str = "es") -> ModelMetadata:
    if not path.exists():
        raise FileNotFoundError(path)

    if path.suffix.lower() == ".json":
        text = path.read_text(encoding="utf-8")
        raw = json.loads(text)
    else:
        with ZipFile(path, "r") as zf:
            member = _find_schema_member(zf)
            data = zf.read(member)
        text = decode_text(data)
        raw = load_schema_json(text)

    model_data = raw.get("model", raw)
    
    tables = _parse_tables(model_data.get("tables", []))
    relationships = _parse_relationships(model_data.get("relationships", []))
    model_name = raw.get("name") or raw.get("modelName") or path.stem

    return ModelMetadata(
        model_name=model_name,
        generated_at=datetime.utcnow(),
        locale=locale,
        source_path=str(path),
        version=raw.get("version"),
        tables=tables,
        relationships=relationships,
    )
