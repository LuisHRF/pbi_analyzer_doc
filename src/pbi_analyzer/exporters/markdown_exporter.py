from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from pbi_analyzer.models.schema import (
    MeasureCategory,
    MeasureModel,
    ModelMetadata,
    TableModel,
)
from pbi_analyzer.processing.dax_format import format_dax


TRANSLATIONS = {
    "es": {
        "title": "Modelo de Datos Power BI",
        "generated": "Generado",
        "summary": "Resumen del Modelo",
        "business_tables": "Tablas de Negocio",
        "total_columns": "Total Columnas",
        "total_measures": "Total Medidas",
        "total_relationships": "Relaciones",
        "tables_measures": "Tablas y Medidas",
        "hidden_table": "Tabla Oculta - Solo Medidas",
        "measures": "Medidas",
        "columns": "Columnas",
        "column": "Columna",
        "type": "Tipo",
        "category": "Categoría",
        "relationships": "Relaciones",
        "from": "Origen",
        "to": "Destino",
        "rel_type": "Tipo",
        "direction": "Dirección",
        "active": "Activa",
        "yes": "Sí",
        "no": "No",
        "format": "Formato",
        "revenue_measures": "Medidas de Ingresos",
        "cost_measures": "Medidas de Costos",
        "margin_measures": "Medidas de Margen",
        "percentage_measures": "Medidas de Porcentaje",
        "kpi_measures": "KPIs",
        "other_measures": "Otras Medidas",
        "quantity_measures": "Medidas de Cantidad",
    },
    "en": {
        "title": "Power BI Data Model",
        "generated": "Generated",
        "summary": "Model Summary",
        "business_tables": "Business Tables",
        "total_columns": "Total Columns",
        "total_measures": "Total Measures",
        "total_relationships": "Relationships",
        "tables_measures": "Tables and Measures",
        "hidden_table": "Hidden Table - Measures Only",
        "measures": "Measures",
        "columns": "Columns",
        "column": "Column",
        "type": "Type",
        "category": "Category",
        "relationships": "Relationships",
        "from": "From",
        "to": "To",
        "rel_type": "Type",
        "direction": "Direction",
        "active": "Active",
        "yes": "Yes",
        "no": "No",
        "format": "Format",
        "revenue_measures": "Revenue Measures",
        "cost_measures": "Cost Measures",
        "margin_measures": "Margin Measures",
        "percentage_measures": "Percentage Measures",
        "kpi_measures": "KPIs",
        "other_measures": "Other Measures",
        "quantity_measures": "Quantity Measures",
    },
}

CATEGORY_ORDER = [
    MeasureCategory.revenue,
    MeasureCategory.cost,
    MeasureCategory.margin,
    MeasureCategory.percentage,
    MeasureCategory.kpi,
    MeasureCategory.quantity,
    MeasureCategory.other,
    MeasureCategory.unknown,
]

CATEGORY_LABELS = {
    MeasureCategory.revenue: "revenue_measures",
    MeasureCategory.cost: "cost_measures",
    MeasureCategory.margin: "margin_measures",
    MeasureCategory.percentage: "percentage_measures",
    MeasureCategory.kpi: "kpi_measures",
    MeasureCategory.quantity: "quantity_measures",
    MeasureCategory.other: "other_measures",
    MeasureCategory.unknown: "other_measures",
}


def _group_measures(measures: List[MeasureModel]) -> Dict[MeasureCategory, List[MeasureModel]]:
    grouped: Dict[MeasureCategory, List[MeasureModel]] = {}
    for m in measures:
        cat = m.category
        if cat not in grouped:
            grouped[cat] = []
        grouped[cat].append(m)
    return grouped


def _render_measure(m: MeasureModel, t: Dict[str, str]) -> str:
    lines = []
    lines.append(f"**{m.name}** *({m.complexity.value})*\n")
    lines.append("```dax")
    lines.append(format_dax(m.expression))
    lines.append("```")
    if m.format_string:
        lines.append(f"*{t['format']}:* `{m.format_string}`\n")
    lines.append("---\n")
    return "\n".join(lines)


def _render_table(table: TableModel, t: Dict[str, str]) -> str:
    lines = []
    
    if table.is_hidden and not table.columns:
        lines.append(f"### {table.name} *({t['hidden_table']})*\n")
    else:
        lines.append(f"### {table.name}\n")
    
    if table.description:
        lines.append(f"{table.description}\n")
    
    if table.columns:
        lines.append(f"**{t['columns']}:**\n")
        lines.append(f"| {t['column']} | {t['type']} | {t['category']} |")
        lines.append("| --- | --- | --- |")
        for c in table.columns:
            lines.append(f"| {c.name} | {c.data_type.value} | {c.category.value} |")
        lines.append("")
    
    if table.measures:
        lines.append(f"**{t['measures']}:**\n")
        grouped = _group_measures(table.measures)
        
        for cat in CATEGORY_ORDER:
            if cat in grouped:
                label_key = CATEGORY_LABELS.get(cat, "other_measures")
                lines.append(f"##### {t[label_key]}\n")
                for m in grouped[cat]:
                    lines.append(_render_measure(m, t))
    
    return "\n".join(lines)


def _render_relationships(metadata: ModelMetadata, t: Dict[str, str]) -> str:
    if not metadata.relationships:
        return ""
    
    lines = []
    lines.append(f"## {t['relationships']}\n")
    lines.append(f"| {t['from']} | {t['to']} | {t['rel_type']} | {t['direction']} | {t['active']} |")
    lines.append("| --- | --- | --- | --- | --- |")
    
    for r in metadata.relationships:
        from_col = f"{r.from_table}.{r.from_column}"
        to_col = f"{r.to_table}.{r.to_column}"
        active = t["yes"] if r.is_active else t["no"]
        lines.append(f"| {from_col} | {to_col} | {r.rel_type.value} | {r.cross_filter.value} | {active} |")
    
    lines.append("")
    return "\n".join(lines)


def generate_markdown(metadata: ModelMetadata, locale: str = "es") -> str:
    t = TRANSLATIONS.get(locale, TRANSLATIONS["es"])
    lines = []
    
    lines.append(f"# {metadata.model_name} - {t['title']}\n")
    lines.append(f"**{t['generated']}:** {metadata.generated_at.strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    lines.append(f"## {t['summary']}\n")
    lines.append(f"- **{t['business_tables']}:** {metadata.table_count}")
    lines.append(f"- **{t['total_columns']}:** {metadata.column_count}")
    lines.append(f"- **{t['total_measures']}:** {metadata.measure_count}")
    lines.append(f"- **{t['total_relationships']}:** {metadata.relationship_count}")
    lines.append("\n---\n")
    
    lines.append(f"## {t['tables_measures']}\n")
    for table in metadata.tables:
        lines.append(_render_table(table, t))
        lines.append("")
    
    lines.append(_render_relationships(metadata, t))
    
    return "\n".join(lines)


def export_markdown(metadata: ModelMetadata, output_path: Path, locale: str = "es") -> Path:
    content = generate_markdown(metadata, locale)
    output_path.write_text(content, encoding="utf-8")
    return output_path
