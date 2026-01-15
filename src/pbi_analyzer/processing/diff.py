from __future__ import annotations

from typing import List, Dict

from pbi_analyzer.models.schema import ModelMetadata

def _index_by_id(items):
    return {item.semantic_id: item for item in items}

def diff_models(old: ModelMetadata, new: ModelMetadata) -> Dict[str, List[dict]]:
    result = {
        "tables_added": [],
        "tables_removed": [],
        "measures_added": [],
        "measures_removed": [],
        "measures_changed": [],
        "columns_added": [],
        "columns_removed": [],
        "columns_changed": [],
        "relationships_added": [],
        "relationships_removed": [],
    }

    old_tables = {t.semantic_id: t for t in old.tables}
    new_tables = {t.semantic_id: t for t in new.tables}

    for sid in new_tables.keys() - old_tables.keys():
        result["tables_added"].append({"name": new_tables[sid].name})
    for sid in old_tables.keys() - new_tables.keys():
        result["tables_removed"].append({"name": old_tables[sid].name})

    for t_new in new.tables:
        t_old = old_tables.get(t_new.semantic_id)
        if not t_old:
            continue

        old_cols = {c.name: c for c in t_old.columns}
        new_cols = {c.name: c for c in t_new.columns}
        for name in new_cols.keys() - old_cols.keys():
            result["columns_added"].append({"table": t_new.name, "column": name})
        for name in old_cols.keys() - new_cols.keys():
            result["columns_removed"].append({"table": t_new.name, "column": name})
        for name in new_cols.keys() & old_cols.keys():
            if new_cols[name].data_type != old_cols[name].data_type or new_cols[name].category != old_cols[name].category:
                result["columns_changed"].append(
                    {
                        "table": t_new.name,
                        "column": name,
                        "from": {"type": old_cols[name].data_type.value, "cat": old_cols[name].category.value},
                        "to": {"type": new_cols[name].data_type.value, "cat": new_cols[name].category.value},
                    }
                )

        old_meas = {m.name: m for m in t_old.measures}
        new_meas = {m.name: m for m in t_new.measures}
        for name in new_meas.keys() - old_meas.keys():
            result["measures_added"].append({"table": t_new.name, "measure": name})
        for name in old_meas.keys() - new_meas.keys():
            result["measures_removed"].append({"table": t_new.name, "measure": name})
        for name in new_meas.keys() & old_meas.keys():
            if new_meas[name].expression.strip() != old_meas[name].expression.strip():
                result["measures_changed"].append({"table": t_new.name, "measure": name})

    old_rels = _index_by_id(old.relationships)
    new_rels = _index_by_id(new.relationships)
    for sid in new_rels.keys() - old_rels.keys():
        result["relationships_added"].append({"id": sid})
    for sid in old_rels.keys() - new_rels.keys():
        result["relationships_removed"].append({"id": sid})

    return result