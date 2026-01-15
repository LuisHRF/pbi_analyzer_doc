from __future__ import annotations

from pbi_analyzer.models.schema import MeasureCategory

KEYWORDS = {
    MeasureCategory.revenue: ("revenue", "ingreso", "venta", "sales"),
    MeasureCategory.cost: ("cost", "costo", "expense", "gasto"),
    MeasureCategory.margin: ("margin", "margen", "profit"),
    MeasureCategory.percentage: ("%", "pct", "ratio", "porc"),
    MeasureCategory.kpi: ("kpi", "score", "target", "objetivo"),
}

def categorize_measure(name: str, description: str = "") -> MeasureCategory:
    text = f"{name} {description}".lower()
    for cat, words in KEYWORDS.items():
        if any(w in text for w in words):
            return cat
    return MeasureCategory.other