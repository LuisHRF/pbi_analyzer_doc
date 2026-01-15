from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Iterator, List, Literal

from .schema import ModelMetadata, ColumnModel, MeasureModel, RelationshipModel, TableModel

@dataclass
class ContextLine:
    kind: Literal["table", "column", "measure", "relationship"]
    id: str
    title: str
    text: str
    table: str | None = None
    column: str | None = None
    measure: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)

def _table_lines(table: TableModel) -> Iterator[ContextLine]:
    yield ContextLine(
        kind = "table",
        id = table.semantic_id,
        title = f"Tabla: {table.name}",
        text = (table.description or "").strip() or "Sin descripción",
        table = table.name,
    )

def _columns_lines(table: TableModel) -> Iterator[ContextLine]:
    for col in table.columns:
        desc = col.description or ""
        text = f"{col.name}: ({col.data_type.value}, {col.category.value}). {desc}".strip()
        yield ContextLine(
            kind = "column",
            id = col.semantic_id,
            title = f"Columna: {table.name}.{col.name}",
            text = text,
            table = table.name,
            column = col.name,
        )

def _measure_lines(table: TableModel) -> Iterator[ContextLine]:
    for m in table.measures:
        desc = m.description or ""
        text = f"{m.name} [{m.category.value} | {m.complexity.value}] {desc}\nDAX: {m.expression}"
        yield ContextLine(
            kind="measure",
            id=m.semantic_id,
            title=f"Medida: {table.name}.{m.name}",
            text=text.strip(),
            table=table.name,
            measure=m.name,
        )


def _relationship_lines(relationships: List[RelationshipModel]) -> Iterator[ContextLine]:
    for r in relationships:
        title = f"Relación: {r.from_table}.{r.from_column} -> {r.to_table}.{r.to_column}"
        text = f"{r.rel_type.value}, {r.cross_filter.value}, active={r.is_active}"
        yield ContextLine(
            kind="relationship",
            id=r.semantic_id,
            title=title,
            text=text,
        )

def build_context_lines(metadata: ModelMetadata) -> List[ContextLine]:
    lines: List[ContextLine] = []
    for t in metadata.tables:
        lines.extend(_table_lines(t))
        lines.extend(_columns_lines(t))
        lines.extend(_measure_lines(t))
    lines.extend(_relationship_lines(metadata.relationships))
    return [line.to_dict() for line in lines]