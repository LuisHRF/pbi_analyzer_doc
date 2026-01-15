from __future__ import annotations

import hashlib
from datetime import datetime
from enum import Enum
from typing import List, Literal, Optional, Union
from pydantic import BaseModel, Field, field_validator, model_validator

def semantic_hash(*parts: str) -> str:
    joined = "|".join(p.strip() for p in parts if p is not None)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()

class DataType(str, Enum):
    string = "string"
    int64 = "int64"
    double = "double"
    decimal = "decimal"
    boolean = "boolean"
    date = "date"
    datetime = "dateTime"
    unknown = "unknown"

class DataCategory(str, Enum):
    descriptive = "descriptive"
    categorical = "categorical"
    temporal = "temporal"
    numeric = "numeric"
    geo = "geo"
    unknown = "unknown"

class MeasureCategory(str, Enum):
    revenue = "revenue"
    cost = "cost"
    quantity = "quantity"
    percentage = "percentage"
    margin = "margin"
    kpi = "kpi"
    other = "other"
    unknown = "unknown"

class ComplexityLevel(str, Enum):
    simple = "simple"
    medium = "medium"
    complex = "complex"
    unknown = "unknown"

class RelationshipType(str, Enum):
    many_to_one = "many:one"
    one_to_one = "one:one"
    one_to_many = "one:many"
    many_to_many = "many:many"
    unknown = "unknown"

class CrossFilterDirection(str, Enum):
    single = "OneDirection"
    both= "BothDirections"
    unknown = "unknown"

class ColumnModel(BaseModel):
    name: str
    data_type: DataType = DataType.unknown
    category: DataCategory = DataCategory.unknown
    description: Optional[str] = None
    format_string: Optional[str] = None
    is_hidden: bool = False
    is_key: bool = False
    is_nullable: bool = True
    display_folder: Optional[str] = None
    semantic_id: str = Field(default_factory=str)

    @model_validator(mode="after")
    def _fill_semantic_id(self) -> ColumnModel:
        if not self.semantic_id:
            self.semantic_id = semantic_hash(
                self.name, self.data_type.value, self.category.value
            )
        return self

class MeasureModel(BaseModel):
    name: str
    expression: str
    description: Optional[str] = None
    format_string: Optional[str] = None
    display_folder: Optional[str] = None
    category: MeasureCategory = MeasureCategory.unknown
    complexity: ComplexityLevel = ComplexityLevel.unknown
    is_hidden: bool = False
    semantic_id: str = Field(default_factory=str)

    @model_validator(mode="after")
    def _fill_semantic_id(self) -> MeasureModel:
        if not self.semantic_id:
            self.semantic_id = semantic_hash(self.name, self.expression)
        return self

class RelationshipModel(BaseModel):
    from_table: str
    from_column: str
    to_table: str
    to_column: str
    rel_type: RelationshipType = RelationshipType.unknown
    cross_filter: CrossFilterDirection = CrossFilterDirection.unknown
    is_active: bool = True
    semantic_id: str = Field(default_factory=str)

    @model_validator(mode="after")
    def _fill_semantic_id(self) -> RelationshipModel:
        if not self.semantic_id:
            self.semantic_id = semantic_hash(
                self.from_table,
                self.from_column,
                self.to_table,
                self.to_column,
                self.rel_type.value,
                self.cross_filter.value,
            )
        return self


class TableModel(BaseModel):
    name: str
    description: Optional[str] = None
    is_hidden: bool = False
    columns: List[ColumnModel] = Field(default_factory=list)
    measures: List[MeasureModel] = Field(default_factory=list)
    semantic_id: str = Field(default_factory=str)

    @model_validator(mode="after")
    def _fill_semantic_id(self) -> TableModel:
        if not self.semantic_id:
            self.semantic_id = semantic_hash(self.name)
        return self


class ModelMetadata(BaseModel):
    model_config = {"extra": "ignore"}
    
    model_name: str
    generated_at: datetime
    locale: Literal["es", "en"] = "es"
    source_path: Optional[str] = None
    version: Optional[str] = None

    tables: List[TableModel] = Field(default_factory=list)
    relationships: List[RelationshipModel] = Field(default_factory=list)

    @field_validator("generated_at", mode="before")
    @classmethod
    def parse_datetime(cls, v: Union[str, datetime]) -> datetime:
        if isinstance(v, str):
            return datetime.fromisoformat(v.replace("Z", "+00:00"))
        return v

    @property
    def table_count(self) -> int:
        return len(self.tables)

    @property
    def column_count(self) -> int:
        return sum(len(t.columns) for t in self.tables)

    @property
    def measure_count(self) -> int:
        return sum(len(t.measures) for t in self.tables)

    @property
    def relationship_count(self) -> int:
        return len(self.relationships)